#!/usr/bin/env python3
"""
Iterative CAD reconstruction using pre-computed analysis results.

This script uses pre-computed results from analyze_loop_translation.py and
analyze_revolve_axis.py to avoid the expensive search phase, then applies
iterative refinement similar to process_all_stls_iterative.py.

Usage:
    python run_pipeline.py [--num-workers N] [--alpha A]
"""
import os
import re
from random import random
import sys
import glob
import time
import json
import argparse
import signal
import subprocess
import numpy as np
import trimesh
from pathlib import Path

# Import matplotlib / pyexpat-dependent modules BEFORE anything that loads
# OCP/cadquery — those bundle a libexpat that breaks Python's pyexpat if
# pulled in first.
import matplotlib  # noqa: F401
import xml.parsers.expat  # noqa: F401

from iou import normalize_mesh, mesh_iou_cpu_boolean
from profiling import log_event
from greedy_search import run_greedy_search
from refine_edges import optimize_edges, render_refined_script, load_solid_from_script


def _drop_nested_entries(entries, plane_dist_tol=1e-3, contain_frac=0.9):
    """Drop entries whose outer loop is contained in another entry's outer loop
    on the same plane. An entry's "outer loop" is the largest-area loop in
    `loops_3d`. Two entries are co-planar iff their normals are parallel (or
    anti-parallel) and the origin offset is perpendicular to that normal
    within `plane_dist_tol`.
    """
    if len(entries) < 2:
        return entries
    try:
        from shapely.geometry import Polygon
    except ImportError:
        return entries

    outers_world = []
    outer_areas = []
    origins = []
    normals = []
    for e in entries:
        loops = e.get('loops_3d') or []
        if not loops:
            outers_world.append(None); outer_areas.append(0); origins.append(None); normals.append(None)
            continue
        areas = e.get('loop_areas') or []
        if areas and len(areas) == len(loops):
            i_outer = int(np.argmax(areas))
        else:
            i_outer = max(range(len(loops)), key=lambda i: len(loops[i]))
        loop = np.array(loops[i_outer], dtype=float)
        if loop.shape[0] > 2 and np.allclose(loop[0], loop[-1]):
            loop = loop[:-1]
        outers_world.append(loop)
        outer_areas.append(float(areas[i_outer]) if areas and len(areas) == len(loops) else 0.0)
        origins.append(np.array(e.get('origin', [0, 0, 0]), dtype=float))
        normals.append(np.array(e.get('normal', [0, 0, 1]), dtype=float))

    keep = [True] * len(entries)
    n = len(entries)
    for i in range(n):
        if outers_world[i] is None or not keep[i]:
            continue
        ni = normals[i]
        ni_n = ni / (np.linalg.norm(ni) + 1e-12)
        # Build a 2D basis on plane i
        if abs(ni_n[2]) < 0.9:
            u = np.cross(ni_n, [0, 0, 1.0])
        else:
            u = np.cross(ni_n, [1.0, 0, 0])
        u = u / (np.linalg.norm(u) + 1e-12)
        v = np.cross(ni_n, u)
        oi = origins[i]
        try:
            poly_i = Polygon((outers_world[i] - oi) @ np.column_stack([u, v]))
            if not poly_i.is_valid:
                poly_i = poly_i.buffer(0)
            if poly_i.is_empty or poly_i.area <= 0:
                continue
        except Exception:
            continue
        for j in range(n):
            if i == j or not keep[j] or outers_world[j] is None:
                continue
            # Co-planarity check
            nj = normals[j]; nj_n = nj / (np.linalg.norm(nj) + 1e-12)
            if abs(abs(np.dot(ni_n, nj_n)) - 1.0) > 1e-3:
                continue
            if abs(np.dot(origins[j] - oi, ni_n)) > plane_dist_tol:
                continue
            # Smaller-area only — keep the bigger one
            if outer_areas[j] >= outer_areas[i] - 1e-9:
                continue
            pts_j_local = (outers_world[j] - oi) @ np.column_stack([u, v])
            try:
                poly_j = Polygon(pts_j_local)
                if not poly_j.is_valid:
                    poly_j = poly_j.buffer(0)
                if poly_j.is_empty:
                    continue
                inter = poly_j.intersection(poly_i).area
                if inter / max(poly_j.area, 1e-12) >= contain_frac:
                    keep[j] = False
            except Exception:
                continue
    return [e for k, e in zip(keep, entries) if k]


# Resolve subprocess scripts from this file's directory so cadfit_release
# is exercised end-to-end regardless of where the pipeline was launched from.
_RELEASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _release_script(name: str) -> str:
    return os.path.join(_RELEASE_DIR, name)


def _release_env():
    """env with PYTHONPATH=_RELEASE_DIR so subprocess scripts import their
    siblings (cadquery_ops, iou, etc.) from cadfit_release/ rather than cwd."""
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = _RELEASE_DIR + (os.pathsep + existing if existing else "")
    # A step killed at its timeout loses block-buffered output, and with it
    # the log of where it stalled.
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _run_group(cmd, timeout=None, **kw):
    """subprocess.run in its own process group, killing the whole group when
    the step ends. subprocess.run's timeout kills only the direct child, so a
    timed-out greedy_search.py left its multiprocessing workers running with
    no parent: 238 of them, holding ~137 GB, after 60 raw ABC parts."""
    if kw.pop('capture_output', False):
        kw['stdout'] = kw['stderr'] = subprocess.PIPE
    proc = subprocess.Popen(cmd, start_new_session=True, **kw)
    try:
        out, err = proc.communicate(timeout=timeout)
        return subprocess.CompletedProcess(cmd, proc.returncode, out, err)
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        proc.wait()


def run_command(cmd, description="", timeout=None):
    """Run a command and return success status"""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*60}")

    start_time = time.time()
    try:
        result = _run_group(cmd, timeout=timeout, env=_release_env())
        duration = time.time() - start_time
        
        log_event("step", step=description, duration=duration, ok=result.returncode == 0)
        if result.returncode == 0:
            print(f"✓ SUCCESS ({duration:.1f}s)")
            if result.stdout:
                print(result.stdout[-500:])  # Last 500 chars
            return True
        else:
            print(f"✗ FAILED ({duration:.1f}s)")
            if result.stderr:
                print(result.stderr[-500:])
            return False
            
    except subprocess.TimeoutExpired:
        duration = time.time() - start_time
        log_event("step", step=description, duration=duration, ok=False, timeout=True)
        print(f"✗ TIMEOUT after {duration:.1f}s")
        return False
    except Exception as e:
        duration = time.time() - start_time
        print(f"✗ ERROR ({duration:.1f}s): {e}")
        return False


def compute_mesh_volume(mesh, normalize=False):
    """Compute volume of a mesh"""
    try:
        if isinstance(mesh, str):
            mesh = trimesh.load(mesh, force='mesh')
        if normalize:
            mesh = normalize_mesh(mesh)
        return abs(mesh.volume)
    except Exception as e:
        print(f"Warning: Could not compute volume: {e}")
        return 0.0

def watertight(mesh, stl_path):
    if not mesh.is_watertight:
        print(f"⚠️  Mesh is not watertight, applying cleanup...")
        try:
            import pymeshlab
            
            # Create temporary path for cleaned mesh
            temp_cleaned_path = stl_path + ".tmp_cleaned.stl"
            
            ms = pymeshlab.MeshSet()
            ms.load_new_mesh(stl_path)
            
            ms.meshing_remove_duplicate_vertices()
            ms.meshing_remove_duplicate_faces()
            ms.meshing_remove_unreferenced_vertices()
            ms.meshing_remove_null_faces()
            
            # Save cleaned mesh
            ms.save_current_mesh(temp_cleaned_path)
            
            # Replace original with cleaned version
            import shutil
            shutil.move(temp_cleaned_path, stl_path)
            
            # Reload to verify
            mesh = trimesh.load(stl_path, force='mesh')
            if mesh.is_watertight:
                print(f"✓ Mesh repaired and is now watertight")
            else:
                print(f"⚠️  Mesh still not watertight after cleanup")
        except ImportError:
            print(f"⚠️  pymeshlab not available for mesh repair")
        except Exception as e:
            print(f"⚠️  Mesh repair failed: {e}")
    else:
        print(f"✓ Mesh is watertight")
    return mesh
    

def _manifold_difference(mesh_a_path, mesh_b_path, output_path, normalize_a, normalize_b):
    """A - B with manifold3d on the same manifolds the IoU uses. trimesh's
    boolean refuses meshes it does not consider watertight, which includes the
    exact-union exports after the STL round trip, so stock refinement silently
    skipped them."""
    import iou as _iou
    ma = _iou._cached_manifold(mesh_a_path, normalize_a)
    mb = _iou._cached_manifold(mesh_b_path, normalize_b)
    if ma is None or mb is None:
        return None
    out = (ma - mb).to_mesh()
    diff = trimesh.Trimesh(np.asarray(out.vert_properties)[:, :3], np.asarray(out.tri_verts), process=False)
    if len(diff.faces) == 0:
        return None
    comps = [c for c in diff.split(only_watertight=False) if abs(c.volume) > 0.01]
    if not comps:
        return None
    diff = comps[0] if len(comps) == 1 else trimesh.util.concatenate(comps)
    diff.export(output_path)
    return True


def _combine_meshes(base_path, op_path, out_path, operation):
    """Refinement result mesh without executing the combined CadQuery script:
    an exact manifold3d cut/union of the two STLs (both already in the
    normalized frame). OCC booleans on compounds holding lofts took > 300 s
    and timed out. Only with --exact-union; returns False otherwise."""
    if os.environ.get('CADFIT_EXACT_UNION') != '1':
        return False
    try:
        import iou as _iou
        a = _iou._cached_manifold(base_path, False)
        b = _iou._cached_manifold(op_path, False)
        if a is None or b is None:
            return False
        r = (a - b) if operation == 'cut' else (a + b)
        out = r.to_mesh()
        if len(out.tri_verts) == 0:
            return False
        trimesh.Trimesh(np.asarray(out.vert_properties)[:, :3], np.asarray(out.tri_verts),
                        process=False).export(out_path)
        print(f"  {operation} applied exactly with manifold3d")
        return True
    except Exception as e:
        print(f"  manifold {operation} failed ({e}); executing the CadQuery script")
        return False


def compute_difference_mesh(mesh_a_path, mesh_b_path, output_path, normalize_a=False, normalize_b=False):
    """Compute difference A - B of two meshes and remove surface-like components"""
    if os.environ.get('CADFIT_EXACT_UNION') == '1':
        try:
            if _manifold_difference(mesh_a_path, mesh_b_path, output_path, normalize_a, normalize_b):
                return True
        except Exception as e:
            print(f"  manifold difference failed ({e}); trying trimesh")
    try:
        mesh_a = trimesh.load(mesh_a_path, force='mesh')
        mesh_b = trimesh.load(mesh_b_path, force='mesh')

        if normalize_a:
            mesh_a = normalize_mesh(mesh_a)
        if normalize_b:
            mesh_b = normalize_mesh(mesh_b)

        mesh_a = watertight(mesh_a, stl_path=mesh_a_path)
        mesh_b = watertight(mesh_b, stl_path=mesh_b_path)
        
        # Compute difference (A - B)
        difference = mesh_a.difference(mesh_b)
        
        if difference is not None and hasattr(difference, 'export'):
            # Filter out surface-like components
            if hasattr(difference, 'split'):
                components = difference.split()
                volume_components = [c for c in components if abs(c.volume) > 0.01]
                
                if volume_components:
                    if len(volume_components) == 1:
                        difference = volume_components[0]
                    else:
                        difference = trimesh.util.concatenate(volume_components)
            
            difference.export(output_path)
            return True
        return False
    except Exception as e:
        print(f"Error computing difference: {e}")
        return False


def compute_union_mesh(mesh_a_path, mesh_b_path, output_path):
    """Compute union of two meshes"""
    try:
        mesh_a = trimesh.load(mesh_a_path, force='mesh')
        mesh_b = trimesh.load(mesh_b_path, force='mesh')
        
        # Compute union
        union = mesh_a.union(mesh_b)
        
        if union is not None and hasattr(union, 'export'):
            union.export(output_path)
            return True
        return False
    except Exception as e:
        print(f"Error computing union: {e}")
        return False


def combine_cadquery_scripts(base_script_path, operation_script_path, output_script_path, operation='cut'):
    """
    Combine two CadQuery scripts using cut or union operation.
    
    Args:
        base_script_path: Path to the base CadQuery script (solid_n)
        operation_script_path: Path to the operation CadQuery script (solid_m)
        output_script_path: Path to save the combined script
        operation: 'cut' for solid_n.cut(solid_m) or 'union' for solid_n.union(solid_m)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Read both scripts
        with open(base_script_path, 'r') as f:
            base_lines = f.readlines()
        
        with open(operation_script_path, 'r') as f:
            operation_lines = f.readlines()
        
        # Process base script - extract body and find result variable
        base_body = []
        base_result_var = "result"
        skip_imports = True
        
        for i, line in enumerate(base_lines):
            # Skip imports at the beginning
            if skip_imports and (line.strip().startswith('import ') or line.strip() == ''):
                if line.strip() != '' or i < 3:  # Skip first few lines including imports
                    continue
                else:
                    skip_imports = False
                    continue
            
            # Stop at export or print statements
            if '.exportStl' in line or line.strip().startswith('print('):
                break
            
            # Track the last result variable assignment
            if ' = ' in line and '.val().exportStl' not in line:
                stripped = line.strip()
                if stripped.startswith('final_result'):
                    base_result_var = stripped.split('=')[0].strip()
                elif stripped.startswith('result'):
                    base_result_var = stripped.split('=')[0].strip()
            
            base_body.append(line)
        
        # Process operation script - extract body and find result variable
        operation_body = []
        operation_result_var = "result"
        skip_imports = True
        in_union_block = False
        
        for i, line in enumerate(operation_lines):
            # Skip imports at the beginning
            if skip_imports and (line.strip().startswith('import ') or line.strip() == ''):
                if line.strip() != '' or i < 3:
                    continue
                else:
                    skip_imports = False
                    continue
            
            # Stop at export or print statements
            if '.exportStl' in line or line.strip().startswith('print('):
                break
            
            # Skip comments about union/export
            if line.strip().startswith('#') and ('Union all solids' in line or 'Export' in line):
                in_union_block = True
                continue
            
            # Track the result variable
            if ' = ' in line and '.val().exportStl' not in line:
                stripped = line.strip()
                if stripped.startswith('result'):
                    operation_result_var = stripped.split('=')[0].strip()
            
            operation_body.append(line)
        
        # Rename variables in operation script to avoid conflicts
        operation_body_renamed = []
        
        for line in operation_body:
            renamed_line = line
            # Add _op suffix to main variables
            renamed_line = renamed_line.replace('solid_', 'solid_op_')
            renamed_line = renamed_line.replace('plane_', 'plane_op_')
            renamed_line = renamed_line.replace('sketch_', 'sketch_op_')
            
            # Fix result variable references more carefully
            if 'result_op_op' in renamed_line:
                renamed_line = renamed_line.replace('result_op_op', 'result_op')
            elif operation_result_var in renamed_line:
                # Use regex-like replacement to handle result variable properly
                import re
                # Replace 'result =' with 'result_op ='
                renamed_line = re.sub(r'\bresult\s*=', 'result_op =', renamed_line)
                # Replace 'result.union' or 'result.cut' with 'result_op.union' or 'result_op.cut'
                renamed_line = re.sub(r'\bresult\.', 'result_op.', renamed_line)
            
            operation_body_renamed.append(renamed_line)
        
        # Build combined script
        combined_lines = []
        
        # Add imports
        combined_lines.append("import cadquery as cq\n")
        combined_lines.append("import math\n")
        combined_lines.append("\n")
        
        # Add base script body
        combined_lines.extend(base_body)
        
        # Add result variable assignment if not already present
        if base_result_var == "result" and not any("result =" in line for line in base_body):
            # Find the last solid variable in base_body
            last_solid_var = None
            for line in reversed(base_body):
                if 'solid_' in line and ' = ' in line and '.extrude' in line:
                    last_solid_var = line.split('=')[0].strip()
                    break
            
            if last_solid_var:
                combined_lines.append(f"result = {last_solid_var}\n")
            elif base_body:
                # Look for result assignment that might have been excluded
                for line in base_lines:
                    if line.strip().startswith('result =') and '.exportStl' not in line:
                        combined_lines.append(line)
                        break
        
        # Add separator comment
        combined_lines.append("\n# ===== Operation Script =====\n")
        
        # Add operation script body
        combined_lines.extend(operation_body_renamed)
        
        # Add the cut/union operation
        combined_lines.append(f"\n# ===== Combine using {operation} =====\n")
        if operation == 'cut':
            combined_lines.append(f"final_result = {base_result_var}.cut(result_op)\n")
        else:  # union — use `.add()` (Compound) and let manifold3d clean it.
            combined_lines.append(f"final_result = {base_result_var}.add(result_op)\n")

        
        # Add export
        stl_output = output_script_path.replace('.py', '.stl')
        combined_lines.append(f"cq.exporters.export(final_result, '{stl_output}')\n")

        combined_lines.append(f"print('Successfully exported combined result to {stl_output}')\n")
        
        # Write combined script
        with open(output_script_path, 'w') as f:
            f.writelines(combined_lines)
        
        return True
        
    except Exception as e:
        print(f"Error combining CadQuery scripts: {e}")
        import traceback
        traceback.print_exc()
        return False


def execute_cadquery_script_file(script_path, timeout=300):
    """Execute a CadQuery script file"""
    try:
        result = _run_group(
            [sys.executable, script_path],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.returncode == 0

    except subprocess.TimeoutExpired:
        print(f"CadQuery script execution timed out after {timeout}s")
        return False
    except Exception as e:
        print(f"Error executing CadQuery script: {e}")
        return False


def refine_with_fillet_chamfer(src_script: str, src_stl: str, gt_stl: str,
                               work_dir: str, tag: str = "refine",
                               normalize: bool = True,
                               timeout: int = 600):
    """Per-edge fillet/chamfer refinement, run in a subprocess for crash isolation.

    OCP's `fillet` / `chamfer` can segfault on degenerate inputs, which would
    kill the main pipeline if run in-process. We invoke `refine_edges.py`
    as a separate Python process; if it crashes or runs over `timeout`, we
    log the failure and keep the unrefined solid.

    Returns `(new_iou, num_ops, new_script_path, new_stl_path)` on improvement,
    else `None`.
    """
    os.makedirs(work_dir, exist_ok=True)
    output_stl = f"{work_dir}/{tag}_refined.stl"
    output_log = f"{work_dir}/{tag}_ops.json"

    worker_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "refine_edges.py")
    cmd = [
        sys.executable, worker_path,
        "--base-script", src_script,
        "--gt-stl", gt_stl,
        "--work-dir", work_dir,
        "--output-stl", output_stl,
        "--output-log", output_log,
        "--operation-type", "both",
    ]
    if not normalize:
        cmd.append("--no-normalize")

    try:
        result = _run_group(cmd, timeout=timeout)
    except subprocess.TimeoutExpired:
        print(f"  [refine] worker exceeded {timeout}s timeout; reverting")
        return None
    except Exception as e:
        print(f"  [refine] worker launch failed: {e}; reverting")
        return None

    if result.returncode != 0:
        print(f"  [refine] worker exited with code {result.returncode} "
              "(possibly OCP segfault); reverting")
        return None

    if not os.path.exists(output_log):
        return None

    try:
        with open(output_log) as f:
            log_data = json.load(f)
    except Exception as e:
        print(f"  [refine] could not parse ops log: {e}")
        return None

    ops = log_data.get("ops", [])
    if not ops:
        return None  # worker decided refinement didn't help

    if not (os.path.exists(output_stl) and os.path.getsize(output_stl) > 0):
        return None

    # Sanity-check on disk: did the refinement actually beat the base?
    disk_iou = mesh_iou_cpu_boolean(gt_stl, output_stl, normalize=normalize)
    base_iou = mesh_iou_cpu_boolean(gt_stl, src_stl, normalize=normalize)
    if disk_iou <= base_iou + 1e-5:
        print(f"  [refine] disk IoU {disk_iou:.6f} ≤ base {base_iou:.6f}; reverting")
        return None

    # Best-effort: emit a self-contained refined CadQuery script too.
    new_script = f"{work_dir}/{tag}_refined.py"
    ops_log_objs = [
        # Reconstruct EdgeOp-like tuples for the renderer.
        type("EdgeOpLite", (), {"edge_index": o["edge_index"],
                                "op_kind": o["op_kind"],
                                "size": o["size"]})()
        for o in ops
    ]
    if not render_refined_script(src_script, ops_log_objs, new_script, output_stl):
        new_script = src_script

    return disk_iou, len(ops), new_script, output_stl


# Phase-3 analysis options, set once in main() and read by every
# run_analysis_steps call (main pass and refinement passes alike).
ANALYSIS_OPTS = {}


def run_analysis_steps(stl_path, output_folder, n_slices=5, delta=0.05, normalize=True, alpha=0.01,
                        filter_sketches=False, filter_threshold=None,
                        filter_model_path=None, filter_norm_path=None,
                        greedy_args=None, analysis_args=None):
    """Run analysis steps to generate translation and revolve analysis.

    If `filter_sketches=True`, runs the DINOv2+MLP loop classifier between
    the loop-splitting (4b/4c) and translation/revolve analysis (5/6) steps.
    The classifier downloads its weights from HuggingFace Hub on first use.
    """
    
    # Ensure output folder exists
    os.makedirs(output_folder, exist_ok=True)
    
    # Define paths
    planar_contours_path = f"{output_folder}/planar_contours.json"
    planar_loops_split_path = f"{output_folder}/planar_loops_split.json"
    axis_sketches_path = f"{output_folder}/axis_sketches.json"
    axis_loops_split_path = f"{output_folder}/axis_loops_split.json"
    loops_split_path = f"{output_folder}/loops_split.json"
    loops_split_revolve_path = f"{output_folder}/loops_split_revolve.json"
    translation_analysis_folder = f"{output_folder}/translation_analysis"
    revolve_analysis_folder = f"{output_folder}/revolve_analysis"

    # Check and repair mesh if not watertight
    print(f"\n🔧 Checking mesh integrity...")
    mesh = trimesh.load(stl_path, force='mesh')
    
    if not mesh.is_watertight:
        print(f"⚠️  Mesh is not watertight, applying cleanup...")
        try:
            import pymeshlab
            
            # Create temporary path for cleaned mesh
            temp_cleaned_path = stl_path + ".tmp_cleaned.stl"
            
            ms = pymeshlab.MeshSet()
            ms.load_new_mesh(stl_path)
            
            ms.meshing_remove_duplicate_vertices()
            ms.meshing_remove_duplicate_faces()
            ms.meshing_remove_unreferenced_vertices()
            ms.meshing_remove_null_faces()
            
            # Save cleaned mesh
            ms.save_current_mesh(temp_cleaned_path)
            
            # Replace original with cleaned version
            import shutil
            shutil.move(temp_cleaned_path, stl_path)
            
            # Reload to verify
            mesh = trimesh.load(stl_path, force='mesh')
            if mesh.is_watertight:
                print(f"✓ Mesh repaired and is now watertight")
            else:
                print(f"⚠️  Mesh still not watertight after cleanup")
        except ImportError:
            print(f"⚠️  pymeshlab not available for mesh repair")
        except Exception as e:
            print(f"⚠️  Mesh repair failed: {e}")
    else:
        print(f"✓ Mesh is watertight")
    
    # Step 1: Extract planar contours
    print(f"\n📐 Step 1/7: Extracting planar contours...")
    if normalize:
        cmd1 = [sys.executable, _release_script("extract_planar_contours.py"), stl_path, "--out", planar_contours_path, "--delta", str(delta), "--normalize"]
    else:
        cmd1 = [sys.executable, _release_script("extract_planar_contours.py"), stl_path, "--out", planar_contours_path, "--delta", str(delta)]
    if not run_command(cmd1, "Extract planar contours", timeout=300):
        return False
    
    # Step 2: Split planar contours loops
    print(f"\n🔄 Step 2/7: Splitting planar contours loops...")
    cmd2 = [sys.executable, _release_script("split_loops.py"), planar_contours_path, "--group-contained", "--out", planar_loops_split_path]
    if not run_command(cmd2, "Split planar loops", timeout=120):
        return False
    
    # Step 3: Extract axis-aligned sketches
    print(f"\n📏 Step 3/7: Extracting axis-aligned sketches...")
    if normalize:
        cmd3 = [sys.executable, _release_script("extract_sketches.py"), stl_path, "--out", axis_sketches_path, "--axis-slices", str(n_slices), "--normalize"]
    else:
        cmd3 = [sys.executable, _release_script("extract_sketches.py"), stl_path, "--out", axis_sketches_path, "--axis-slices", str(n_slices)]
    if ANALYSIS_OPTS.get('event_slices'):
        cmd3 += ["--event-slices"]
    if ANALYSIS_OPTS.get('detect_directions'):
        # Step 3a: Gauss-map extrusion directions beyond X/Y/Z and planar caps.
        directions_path = f"{output_folder}/directions.json"
        cmd3a = [sys.executable, _release_script("detect_directions.py"), stl_path, "--out", directions_path]
        if run_command(cmd3a, "Detect extrusion directions", timeout=120):
            cmd3 += ["--directions", directions_path]
    if not run_command(cmd3, "Extract axis-aligned sketches", timeout=300):
        return False
    
    # Step 4: Split axis-aligned sketches loops
    print(f"\n🔄 Step 4/7: Splitting axis-aligned sketches loops...")
    cmd4 = [sys.executable, _release_script("split_loops.py"), axis_sketches_path, "--group-contained", "--out", axis_loops_split_path]
    # 120 s was too tight for dense raw ABC parts (stock run of 00002086 took
    # 119 s; the next run timed out). On failure, drop any stale or partial
    # output so Step 4b falls back to the planar loops alone.
    if not run_command(cmd4, "Split axis loops", timeout=300):
        print("failed; continuing with planar loops only")
        for path in (axis_loops_split_path, axis_loops_split_path + '.tmp'):
            if os.path.exists(path):
                os.remove(path)
    
    # Step 4b: Combine both split loop JSONs for extrusion
    print(f"\n🔗 Step 4b/7: Combining split loops from both sources...")
    if os.path.exists(planar_loops_split_path) and os.path.exists(axis_loops_split_path):
        with open(planar_loops_split_path, 'r') as f:
            planar_loops = json.load(f)
        with open(axis_loops_split_path, 'r') as f:
            axis_loops = json.load(f)

        combined_loops = planar_loops + axis_loops
        n_pre = len(combined_loops)
        combined_loops = _drop_nested_entries(combined_loops)

        with open(loops_split_path, 'w') as f:
            json.dump(combined_loops, f, indent=2)

        n_dropped = n_pre - len(combined_loops)
        print(f"✓ Combined {len(planar_loops)} planar + {len(axis_loops)} axis "
              f"→ {len(combined_loops)} ({n_dropped} dropped as nested)")
    elif os.path.exists(planar_loops_split_path):
        loops_split_path = planar_loops_split_path
    elif os.path.exists(axis_loops_split_path):
        loops_split_path = axis_loops_split_path
    else:
        with open(loops_split_path, 'w') as f:
            json.dump([], f, indent=2)
        
    
    # Step 4c: Create revolve-specific JSON (axis sketches without splitting)
    print(f"\n🔗 Step 4c/7: Preparing axis sketches for revolve detection (unsplit)...")
    try:
        with open(axis_sketches_path, 'r') as f:
            axis_data = json.load(f)
        
        # Save as loops_split_revolve.json
        with open(loops_split_revolve_path, 'w') as f:
            json.dump(axis_data, f, indent=2)
        
        print(f"✓ Saved {len(axis_data)} sketches for revolve analysis")

    except Exception as e:
        print(f"✗ Error preparing revolve data: {e}")
        return False

    # Optional: DINOv2-based loop classifier. Drops loops that the model
    # judges unlikely to be useful sketch primitives, shrinking the search
    # space for translation/revolve analysis and greedy reconstruction.
    if filter_sketches:
        print(f"\n🤖 Filtering loops with DINOv2+MLP classifier...")
        try:
            from filter_loops import filter_jsons_inplace
            to_filter = [p for p in (loops_split_path, loops_split_revolve_path)
                         if os.path.exists(p)]
            filter_jsons_inplace(
                stl_path, to_filter,
                threshold=filter_threshold,
                model_path=filter_model_path,
                norm_path=filter_norm_path,
            )
        except Exception as e:
            print(f"⚠️  Sketch filtering failed ({type(e).__name__}: {e}); "
                  "continuing with unfiltered loops")

    # Step 5: Run translation analysis
    print(f"\n📊 Step 5/7: Running translation analysis...")
    # CADFIT_INNER_WORKERS overrides everything (useful when wrapping the
    # pipeline in an outer process pool — keep inner at 1 to avoid
    # over-subscription). Otherwise fall back to the auto-sized default.
    if "CADFIT_INNER_WORKERS" in os.environ:
        inner_workers = max(1, int(os.environ["CADFIT_INNER_WORKERS"]))
    else:
        inner_workers = max(4, os.cpu_count() // max(int(os.environ.get("CADFIT_MAX_PARALLEL", "2")), 1))
    cmd5 = [sys.executable, _release_script("analyze_loop_translation.py"), loops_split_path, stl_path,
            "--output-folder", translation_analysis_folder, "--num-workers", str(inner_workers), "--no-plots"]
    if normalize:
        cmd5.append("--normalize")
    if analysis_args:
        cmd5.extend(analysis_args)
    if not run_command(cmd5, "Translation analysis", timeout=3600):
        return False
    
    # Step 6: Run revolve analysis
    print(f"\n🔄 Step 6/7: Running revolve analysis...")
    cmd6 = [sys.executable, _release_script("analyze_revolve_axis.py"), loops_split_revolve_path, stl_path,
            "--output-folder", revolve_analysis_folder,
            "--num-workers", str(inner_workers),
            "--angle-min", "0", "--angle-max", "90", "--step", "90", "--cd-threshold", "0.01", "--no-plots"]
    if normalize:
        cmd6.append("--normalize")
    if not run_command(cmd6, "Revolve analysis", timeout=3600):
        return False
    
    if ANALYSIS_OPTS.get('sweep_loft'):
        # Step 6b: loft / sweep candidates by cross-section tracking.
        print(f"\n🌀 Step 6b: Tracking sections for loft/sweep candidates...")
        cmd6b = [sys.executable, _release_script("analyze_sweep_loft.py"), loops_split_path, stl_path,
                 "--out", f"{output_folder}/sweep_loft_candidates.json"]
        if normalize:
            cmd6b.append("--normalize")
        run_command(cmd6b, "Loft/sweep analysis", timeout=300)

    if ANALYSIS_OPTS.get('section_extrude'):
        # Step 6c: whole-part section extrusions (one per axis).
        print(f"\n▭ Step 6c: Section-extrusion candidates...")
        # The main pass may run on a decimated copy (see process_single_stl);
        # --section-original sections the undecimated input instead.
        sec_src = ANALYSIS_OPTS.get('original_of', {}).get(stl_path, stl_path) \
            if ANALYSIS_OPTS.get('section_original') else stl_path
        cmd6c = [sys.executable, _release_script("section_extrude.py"), sec_src,
                 "--out", f"{output_folder}/section_extrude_candidates.json"]
        if normalize:
            cmd6c.append("--normalize")
        run_command(cmd6c, "Section extrusion", timeout=300)

    # Step 7: Run greedy CAD reconstruction with precomputed operations
    print(f"\n🏗️  Step 7/7: Running greedy CAD reconstruction with precomputed operations...")
    score_gt = ANALYSIS_OPTS.get('original_of', {}).get(stl_path, stl_path) \
        if ANALYSIS_OPTS.get('score_original') else stl_path
    cmd7 = [sys.executable, _release_script("greedy_search.py"),
            loops_split_path, loops_split_revolve_path, score_gt,
            translation_analysis_folder, revolve_analysis_folder,
            "--output-folder", output_folder,
            "--num-workers", str(inner_workers)]
    if normalize:
        cmd7.append("--normalize")
    cmd7.extend(["--alpha", str(alpha)])
    if greedy_args:
        cmd7.extend(greedy_args)
    # The coverage pass (at most CADFIT_COVERAGE_MAX_S, default 600 s, plus the try in progress)
    # gets its own time, so it cannot use up the search's.
    limit = 3000 + (900 if os.environ.get('CADFIT_COVERAGE_GREEDY') == '1' else 0)
    if not run_command(cmd7, "Greedy CAD reconstruction", timeout=limit):
        return False
    
    return True


def _winding_repair_if_open(stl_path: str) -> str:
    """For an open input mesh, return its winding-number solid (gwn_repair.py),
    cached in a `.gwn/` subfolder next to the input so it is built once per
    part and is not picked up as another input STL; otherwise `stl_path`.
    Every downstream step (sketch extraction, greedy IoU, refinement) then
    sees the solid the soup judge scores against; the final IoU report still
    uses the original input."""
    try:
        mesh = trimesh.load(stl_path, force='mesh')
        # Watertight multi-body meshes are left alone too: the grid solid is
        # coarser than the exact union, and on the 9 such held-out abc60b
        # parts repair lost (mean 0.797 -> 0.753, 0.93 -> 0.81 on 00000300).
        if mesh.is_watertight:
            return stl_path
        from gwn_repair import repair_to_winding_solid
        cache_dir = os.path.join(os.path.dirname(os.path.abspath(stl_path)), '.gwn')
        os.makedirs(cache_dir, exist_ok=True)
        out = repair_to_winding_solid(stl_path, os.path.join(cache_dir, os.path.basename(stl_path)))
        return out or stl_path
    except Exception as e:
        print(f"⚠️  Winding-number repair failed ({e}); using the input mesh")
        return stl_path


def _voxel_remesh(mesh, pitch, max_points=5_000_000):
    """Filled voxel grid of `mesh` at `pitch`, meshed by marching cubes.

    Occupancy comes from area-uniform surface samples, not trimesh's
    voxelized(), which subdivides every face until its edges are shorter than
    the pitch: on long sliver triangles that is 4^k faces per triangle, and on
    00247424 it grew past 100 GB until the node's OOM killer also took the
    CadQuery workers of the parts running next to it."""
    from trimesh.voxel import VoxelGrid
    from trimesh.voxel.ops import sparse_to_matrix
    n = int(np.clip(32.0 * mesh.area / pitch ** 2, 100_000, max_points))  # 8/pitch^2 left holes that fill() leaked through
    pts, _ = trimesh.sample.sample_surface(mesh, n, seed=0)
    pts = np.vstack([pts, mesh.vertices])
    origin = pts.min(axis=0)
    index = np.round((pts - origin) / pitch).astype(np.int64)
    # Indices start at 0: origin is the minimum of the samples.
    filled = VoxelGrid(sparse_to_matrix(index)).fill()
    # VoxelGrid.marching_cubes returns index coordinates and ignores the grid
    # transform (trimesh 4.x): the old m.voxelized(...).fill().marching_cubes
    # fallback handed the pipeline a mesh scaled by 1/pitch.
    rm = filled.marching_cubes.copy()
    rm.apply_scale(pitch)
    rm.apply_translation(origin)
    return rm


def _decimate_input_if_needed(stl_path: str, output_folder: str,
                               target_faces: int = 30_000, stall_keep_faces: int = 300_000) -> str:
    """If the input STL has more than `target_faces`, write a decimated copy
    into `output_folder/decimated_input.stl` and return that path. Otherwise
    return the original path unchanged. All downstream sketch-extraction
    steps then operate on a much smaller mesh, with massive runtime savings
    on dense CAD STLs (100k–900k faces).

    The decimated mesh is used for sketch extraction only; the IoU function
    does its own alpha-wrap on whatever STL it's given, so accuracy of the
    final IoU is unaffected as long as decimation preserves overall shape.
    """
    try:
        m = trimesh.load(stl_path, force='mesh')
    except Exception as e:
        print(f"⚠️  Could not load input STL for decimation check: {e}")
        return stl_path
    if len(m.faces) <= target_faces:
        return stl_path
    out_path = os.path.join(output_folder, "decimated_input.stl")
    os.makedirs(output_folder, exist_ok=True)
    n_in = len(m.faces)

    # Tier 1: fast_simplification (pure C++, robust, preserves CAD geometry
    # exactly). Iterate target_reduction since a single pass under-reduces on
    # heavily non-manifold meshes. pymeshlab's quadric_edge_collapse SEGFAULTS
    # on some large non-watertight STLs, so it's avoided entirely.
    try:
        import fast_simplification
        v = np.asarray(m.vertices, dtype=np.float64)
        f = np.asarray(m.faces, dtype=np.int32)
        for _ in range(6):
            if len(f) <= target_faces * 1.1:
                break
            red = min(max(1.0 - target_faces / len(f), 0.1), 0.95)
            v, f = fast_simplification.simplify(v, f, target_reduction=red)
        if len(f) <= target_faces * 1.3:
            trimesh.Trimesh(vertices=v, faces=f, process=False).export(out_path)
            print(f"📉 Decimated input {n_in:,} → {len(f):,} faces (fast_simplification) → {out_path}")
            return out_path
        # A mesh that stalls at a moderate size is kept as it is. This is what every
        # stalled dev part already got: the voxel tier below needs scikit-image, which
        # the ORCD env lacks, so it failed into "using original" -- but only after
        # trimesh's voxelizer, which on 00247424 (a 0.006-thick plate of slivers)
        # exhausted the node's memory. A pitch coarser than that plate would also
        # thicken it 3x.
        if len(f) <= stall_keep_faces:
            print(f"   fast_simplification stalled at {len(f):,} faces; keeping the {n_in:,}-face input")
            return stl_path
        # else fall through to voxel remesh — topology blocked the collapse.
        print(f"   fast_simplification stalled at {len(f):,} faces; voxel-remeshing")
    except Exception as e:
        print(f"⚠️  fast_simplification failed ({e}); voxel-remeshing")

    # Tier 2: voxel remesh — topology-agnostic, always yields a clean
    # watertight mesh. Loses some sharp-edge fidelity but keeps the pipeline
    # alive on pathological meshes that no edge-collapse can reduce.
    try:
        diag = float(np.linalg.norm(m.extents))
        for res in (128, 96, 72):
            pitch = diag / res
            rm = _voxel_remesh(m, pitch)
            if len(rm.faces) <= target_faces * 1.5:
                rm.export(out_path)
                print(f"📉 Voxel-remeshed input {n_in:,} → {len(rm.faces):,} faces (res={res}) → {out_path}")
                return out_path
        # Last resort: take whatever the coarsest voxel gave.
        rm.export(out_path)
        print(f"📉 Voxel-remeshed input {n_in:,} → {len(rm.faces):,} faces (coarsest) → {out_path}")
        return out_path
    except Exception as e:
        print(f"⚠️  Decimation failed ({e}); using original {n_in:,}-face mesh")
        return stl_path


def _refine_improves(gt_stl, current_stl, new_stl, what):
    """CADFit++ refinement guard: stock applies every cut/union unconditionally;
    accept it only if IoU against the ground truth does not drop."""
    before = mesh_iou_cpu_boolean(gt_stl, current_stl, normalize=True)
    after = mesh_iou_cpu_boolean(gt_stl, new_stl, normalize=True)
    log_event("refine_guard", op=what, before=before, after=after, accepted=after >= before - 1e-6)
    if after < before - 1e-6:
        print(f"✗ Rejected {what}: IoU {before:.6f} -> {after:.6f}; keeping previous reconstruction")
        return False
    print(f"  [guard] {what}: IoU {before:.6f} -> {after:.6f}")
    return True


def process_single_stl(stl_path, alpha=0.01, folder_name="search_greedy_parallel",
                                   over_threshold=0.02, under_threshold=0.01, max_iterations=5,
                                   apply_fillet_chamfer=False, keep_history=False,
                                   filter_sketches=False, filter_threshold=None,
                                   filter_model_path=None, filter_norm_path=None,
                                   greedy_args=None, analysis_args=None, guard_refine=False,
                                   gwn_repair=False):
    """Process a single STL file with iterative refinement using precomputed analysis"""
    stl_name = os.path.basename(stl_path)
    stl_id = os.path.splitext(stl_name)[0]

    print(f"\n{'#'*80}")
    print(f"PROCESSING: {stl_name}")
    print(f"STL ID: {stl_id}")
    print(f"Full path: {stl_path}")
    print(f"{'#'*80}")

    total_start_time = time.time()
    log_event("stl_start", stl=stl_path)

    # Get the output folder path
    output_folder = f"{folder_name}/{stl_id}"
    os.makedirs(output_folder, exist_ok=True)

    # Decimate the input STL once if it's too dense — every downstream step
    # then loads this smaller mesh. The original stl_path is still used as
    # the canonical ground truth in the final IoU report.
    original_stl_path = stl_path
    if gwn_repair:
        stl_path = _winding_repair_if_open(stl_path)
    # The final report and the single-candidate safety net below must score
    # against the solid the search targeted: against a raw open soup the
    # safety net swapped a lone candidate (0.17 by the soup judge) in for
    # beam's 0.51 model on 00001945.
    reference_gt_path = stl_path
    stl_path = _decimate_input_if_needed(stl_path, output_folder)
    if stl_path != reference_gt_path:
        ANALYSIS_OPTS.setdefault('original_of', {})[stl_path] = reference_gt_path

    # If the input STL is non-watertight or composed of multiple bodies, save
    # the alpha-wrap surface alongside the outputs — that is what `iou.py`
    # actually feeds into manifold3d, so inspecting it is the cleanest way to
    # diagnose IoU failures.
    alphawrap_path = None
    try:
        _m = trimesh.load(stl_path, force='mesh')
        _multi = getattr(_m, 'body_count', 1) > 1
        if (not _m.is_watertight) or _multi:
            from iou import _alpha_wrap
            wrapped = _alpha_wrap(_m)
            alphawrap_path = f"{output_folder}/{stl_id}_alphawrap.stl"
            wrapped.export(alphawrap_path)
            print(f"⚠️  Input mesh is not single-body watertight "
                  f"(watertight={_m.is_watertight}, bodies={getattr(_m, 'body_count', 1)}); "
                  f"saved alpha-wrap → {alphawrap_path}")
    except Exception as e:
        print(f"⚠️  Could not check / write alpha-wrap: {e}")

    # Initial reconstruction (steps 1-7)
    print(f"\n🚀 INITIAL RECONSTRUCTION")
    print(f"{'='*80}")

    if not run_analysis_steps(stl_path, output_folder, normalize=True,
                                filter_sketches=filter_sketches,
                                filter_threshold=filter_threshold,
                                filter_model_path=filter_model_path,
                                filter_norm_path=filter_norm_path,
                                greedy_args=greedy_args, alpha=alpha, analysis_args=analysis_args):
        print(f"✗ Failed to complete analysis steps for {stl_name}")
        if ANALYSIS_OPTS.get('exec_verify'):
            _early_fallback(stl_id, original_stl_path, reference_gt_path, output_folder, total_start_time,
                            'analysis failed')
        return
    
    # Get the reconstructed mesh path
    reconstructed_path = f"{output_folder}/best_greedy_parallel.stl"
    
    if not os.path.exists(reconstructed_path):
        print(f"✗ Reconstructed mesh not found: {reconstructed_path}")
        if ANALYSIS_OPTS.get('exec_verify'):
            _early_fallback(stl_id, original_stl_path, reference_gt_path, output_folder, total_start_time,
                            'no search output')
        return
    
    current_reconstruction = reconstructed_path
    current_cadquery_script = f"{output_folder}/best_greedy_parallel.py"
    iteration = 0
    
    # Check if initial CadQuery script exists
    if not os.path.exists(current_cadquery_script):
        print(f"✗ CadQuery script not found: {current_cadquery_script}")
        return
    
    # Iterative refinement loop. Residual meshes (the proposals' source) come
    # from the copy the search ran on, like sketch extraction; with
    # --score-original, acceptance and volume ratios use the undecimated input.
    refine_gt = reference_gt_path if ANALYSIS_OPTS.get('score_original') else stl_path
    print(f"\n🔧 REFINEMENT PHASE: Removing over-reconstruction and adding under-reconstruction")
    print(f"{'='*80}")

    under_volume = 10
    
    while iteration < max_iterations and under_volume > under_threshold:
        iteration += 1
        print(f"\n{'='*60}")
        print(f"ITERATION {iteration}")
        print(f"{'='*60}")
        
        # Compute over-reconstruction (reconstructed - ground_truth)
        over_recon_path = f"{output_folder}/over_reconstruction_{iteration}.stl"
        
        print(f"\nComputing over-reconstruction...")
        if not compute_difference_mesh(current_reconstruction, stl_path, over_recon_path, 
                                      normalize_a=False, normalize_b=True):
            print("✗ Could not compute over-reconstruction")
            break
        
        if not os.path.exists(over_recon_path):
            print("✗ Over-reconstruction file not created")
            break
        
        over_volume = compute_mesh_volume(over_recon_path)
        gt_mesh_volume = compute_mesh_volume(refine_gt, normalize=True)
        over_ratio = over_volume / gt_mesh_volume if gt_mesh_volume > 0 else 0
        print(f"Over-reconstruction volume: {over_ratio:.6f}")

        
        
        #     break
        
        # Handle over-reconstruction if volume > threshold
        if over_volume > over_threshold:
            print(f"\n🔨 Processing over-reconstruction (volume = {over_volume:.6f} > {over_threshold})")
            
            # Run analysis on over-reconstruction
            over_output = f"{output_folder}/refine_over_{iteration}"
            
            if not run_analysis_steps(over_recon_path, over_output, normalize=False,
                                      greedy_args=greedy_args, alpha=alpha, analysis_args=analysis_args):
                print("✗ Failed to analyze over-reconstruction")
                break
            
            cutting_solid_path = f"{over_output}/best_greedy_parallel.stl"
            cutting_script_path = f"{over_output}/best_greedy_parallel.py"
            
            if not os.path.exists(cutting_solid_path):
                print("✗ Cutting solid not created")
                break
            
            # Combine scripts with cut operation
            cut_script_path = f"{output_folder}/reconstruction_cut_{iteration}.py"
            
            if not combine_cadquery_scripts(current_cadquery_script, cutting_script_path,
                                          cut_script_path, operation='cut'):
                print("✗ Failed to combine scripts for cut")
                break
            
            # Execute combined script (with exact-union, the mesh is the exact
            # manifold difference of the two STLs; the script stays the CAD program)
            if not _combine_meshes(current_reconstruction, cutting_solid_path,
                                   f"{output_folder}/reconstruction_cut_{iteration}.stl", 'cut') \
                    and not execute_cadquery_script_file(cut_script_path, timeout=300):
                print("✗ Failed to execute cut script")
                break
            
            # Update current reconstruction
            new_reconstruction = f"{output_folder}/reconstruction_cut_{iteration}.stl"
            
            if os.path.exists(new_reconstruction):
                if guard_refine and not _refine_improves(refine_gt, current_reconstruction, new_reconstruction, 'cut'):
                    break
                current_reconstruction = new_reconstruction
                current_cadquery_script = cut_script_path
                print(f"✓ Applied cut operation")
            else:
                print("✗ Cut operation did not produce output")
                break

        # Compute under-reconstruction (ground_truth - reconstructed)
        under_recon_path = f"{output_folder}/under_reconstruction_{iteration}.stl"
        
        print(f"\nComputing under-reconstruction...")
        if not compute_difference_mesh(stl_path, current_reconstruction, under_recon_path,
                                      normalize_a=True, normalize_b=False):
            print("✗ Could not compute under-reconstruction")
            break
        
        if not os.path.exists(under_recon_path):
            print("✗ Under-reconstruction file not created")
            break
        
        under_volume = compute_mesh_volume(under_recon_path)
        gt_mesh_volume = compute_mesh_volume(refine_gt, normalize=True)
        under_ratio = under_volume / gt_mesh_volume if gt_mesh_volume > 0 else 0
        print(f"Under-reconstruction volume: {under_ratio:.6f}")
        
        # Handle under-reconstruction if volume > threshold
        if under_volume > under_threshold:
            print(f"\n➕ Processing under-reconstruction (volume = {under_volume:.6f} > {under_threshold})")
            
            # Run analysis on under-reconstruction
            under_output = f"{output_folder}/refine_under_{iteration}"
            
            if not run_analysis_steps(under_recon_path, under_output, normalize=False,
                                      greedy_args=greedy_args, alpha=alpha, analysis_args=analysis_args):
                print("✗ Failed to analyze under-reconstruction")
                # Continue anyway to try next iteration
                continue
            
            additional_solid_path = f"{under_output}/best_greedy_parallel.stl"
            additional_script_path = f"{under_output}/best_greedy_parallel.py"
            
            if not os.path.exists(additional_solid_path):
                print("✗ Additional solid not created")
                continue
            
            # Combine scripts with union operation
            union_script_path = f"{output_folder}/reconstruction_union_{iteration}.py"
            
            if not combine_cadquery_scripts(current_cadquery_script, additional_script_path,
                                          union_script_path, operation='union'):
                print("✗ Failed to combine scripts for union")
                continue
            
            # Execute combined script (exact manifold union with --exact-union)
            if not _combine_meshes(current_reconstruction, additional_solid_path,
                                   f"{output_folder}/reconstruction_union_{iteration}.stl", 'union') \
                    and not execute_cadquery_script_file(union_script_path, timeout=300):
                print("✗ Failed to execute union script")
                continue
            
            # Update current reconstruction
            new_reconstruction = f"{output_folder}/reconstruction_union_{iteration}.stl"
            
            if os.path.exists(new_reconstruction):
                if guard_refine and not _refine_improves(refine_gt, current_reconstruction, new_reconstruction, 'union'):
                    continue
                current_reconstruction = new_reconstruction
                current_cadquery_script = union_script_path
                print(f"✓ Applied union operation")
            else:
                print("✗ Union operation did not produce output")
                continue

        # Fillet / chamfer refinement on the current solid.
        if apply_fillet_chamfer:
            print(f"\n✨ Fillet/chamfer refinement (iteration {iteration})")
            refine_dir = f"{output_folder}/refine_fc_{iteration}"
            try:
                refined = refine_with_fillet_chamfer(
                    src_script=current_cadquery_script,
                    src_stl=current_reconstruction,
                    gt_stl=stl_path,
                    work_dir=refine_dir,
                    tag=f"iter{iteration}",
                    normalize=True,
                )
            except Exception as e:
                print(f"  ✗ Fillet/chamfer refinement raised: {e}")
                refined = None
            if refined is not None:
                best_iou, num_ops, new_script, new_stl = refined
                current_reconstruction = new_stl
                current_cadquery_script = new_script
                print(f"  ✓ Applied {num_ops} edge op(s) → IoU {best_iou:.6f}")
            else:
                print(f"  No fillet/chamfer improvement; keeping current solid")

    # Save final result. The saved .py is for human inspection — strip any
    # cq.exporters.export(...) and trailing print(...) calls so the file is
    # just the build sequence.
    final_output = f"{output_folder}/best_greedy_parallel_iterative.stl"
    final_script_output = f"{output_folder}/best_greedy_parallel_iterative.py"

    def _copy_script_stripped(src, dst):
        with open(src) as f:
            lines = f.readlines()
        out = [ln for ln in lines
               if 'cq.exporters.export' not in ln
               and not ln.lstrip().startswith('print(')]
        with open(dst, 'w') as f:
            f.writelines(out)

    import shutil
    if current_reconstruction != reconstructed_path:
        shutil.copy(current_reconstruction, final_output)
        _copy_script_stripped(current_cadquery_script, final_script_output)
        print(f"\n✓ Saved final result: {final_output}")
    else:
        shutil.copy(reconstructed_path, final_output)
        _copy_script_stripped(current_cadquery_script, final_script_output)
        print(f"\n✓ No refinement needed, saved initial result: {final_output}")
    
    # Compute final IoU via CPU mesh booleans
    print(f"\n📊 COMPUTING FINAL IOU (CPU mesh booleans)")
    print(f"{'='*80}")

    iou_start = time.time()
    # Final IoU is reported against the un-decimated GT (the winding-number
    # solid under --gwn-repair) — the decimated copy only sped up sketch extraction.
    final_iou = mesh_iou_cpu_boolean(reference_gt_path, final_output, normalize=True, verbose=True)

    # Safety net: a candidate from greedy's evaluated_operations may score
    # higher than the greedy combination when evaluated against the
    # un-decimated GT. If so, swap in the best candidate.
    eval_path = os.path.join(output_folder, "evaluated_operations.json")
    if os.path.exists(eval_path):
        try:
            with open(eval_path, 'r') as _f:
                evaluated = json.load(_f)
        except Exception:
            evaluated = []
        best_candidate = None
        best_candidate_iou = final_iou
        for op in evaluated:
            stl_p = op.get('stl_path')
            if not stl_p or not os.path.exists(stl_p):
                continue
            try:
                iou = mesh_iou_cpu_boolean(reference_gt_path, stl_p, normalize=True, verbose=False)
            except Exception:
                continue
            if iou is not None and iou > best_candidate_iou + 1e-6:
                best_candidate_iou = iou
                best_candidate = op
        if best_candidate is not None:
            import shutil
            print(f"⚠️  Single candidate beats greedy: {best_candidate_iou:.6f} > {final_iou:.6f} — swapping in {best_candidate.get('script_path', '?')}")
            shutil.copy2(best_candidate['stl_path'], final_output)
            sp = best_candidate.get('script_path')
            if sp and os.path.exists(sp):
                _copy_script_stripped(sp, final_script_output)
            final_iou = best_candidate_iou
    exec_record = None
    if ANALYSIS_OPTS.get('exec_verify'):
        # Deliver what the program builds: execute it (and its fused variant),
        # judge each executed shape against the target, keep the best valid one.
        import exec_verify
        print(f"\n🧪 EXEC-VERIFY: executing the final program")
        try:
            alts = [('search', f"{output_folder}/best_greedy_parallel.py")]
            ev_ops = [op for op in (evaluated if os.path.exists(eval_path) else [])
                      if op.get('script_path') and op.get('op', 'add') != 'cut']
            # Fallbacks that do not depend on composing booleans: the three best
            # single candidates and the best whole-part section extrusion
            # (scored against the input, so a valid one survives a failed search).
            ev_ops.sort(key=lambda o: -o.get('iou', 0.0))
            for k, op in enumerate(ev_ops[:3]):
                alts.append(('single' if k == 0 else f'single{k + 1}', op['script_path']))
            sec = [op for op in ev_ops if '_section_' in os.path.basename(op['script_path'])]
            if sec and sec[0] not in ev_ops[:3]:
                alts.append(('section', sec[0]['script_path']))
            exec_record = exec_verify.verify(os.path.abspath(final_script_output),
                                             os.path.abspath(reference_gt_path),
                                             os.path.abspath(f"{output_folder}/exec_verify"), alts)
        except Exception as e:  # noqa: BLE001
            exec_record = {'chosen': None, 'error': f'{type(e).__name__}: {e}'}
        for k, v in (exec_record.get('variants') or {}).items():
            print(f"   {k}: built={v.get('built')} valid={v.get('valid')} iou_exec={v.get('iou_exec', 0):.6f}"
                  f" {v.get('error') or ''}")
        if exec_record.get('chosen'):
            _copy_script_stripped(exec_record['program'], final_script_output)
            shutil.copy2(exec_record['stl'], final_output)
            print(f"   ✓ delivered '{exec_record['chosen']}' program and its executed shape")
            final_iou = exec_record['variants'][exec_record['chosen']]['iou_exec']
            if not exec_record.get('chosen_valid'):
                print(f"   ⚠️  no variant is OCC-valid: validity-gated result 0")
        else:
            # Nothing built (or verification raised): the outputs left in place
            # are the unverified mesh-scored model, so the gated result is 0.
            exec_record['chosen_valid'] = False
            exec_record['validity_gated_iou'] = 0.0
            exec_record['delivered_unverified'] = True
            print(f"   ✗ no variant builds: delivering the unverified search output, validity-gated result 0")
        log_event("exec_verify", stl=stl_path, record=exec_record)
    iou_duration = time.time() - iou_start

    print(f"✓ Final IoU: {final_iou:.6f}  (CPU boolean took {iou_duration:.2f}s)")

    total_duration = time.time() - total_start_time
    log_event("stl_done", stl=stl_path, duration=total_duration, final_iou=final_iou,
              final_check_duration=iou_duration)

    # Save IoU to JSON file
    iou_output_path = f"{output_folder}/final_iou.json"
    iou_data = {
        "final_iou": final_iou,
        "stl_id": stl_id,
        "ground_truth": original_stl_path,
        "reconstruction": final_output,
        "num_iterations": iteration,
        "duration": total_duration
    }
    if exec_record is not None:
        iou_data["exec_verify"] = exec_record
    with open(iou_output_path, 'w') as f:
        json.dump(iou_data, f, indent=2)
    print(f"✓ IoU data saved to {iou_output_path}")

    # Clean up intermediate artifacts unless history is requested.
    if not keep_history:
        greedy_stl = f"{output_folder}/best_greedy_parallel.stl"
        greedy_py = f"{output_folder}/best_greedy_parallel.py"
        greedy_iou_json = f"{output_folder}/greedy_final_iou.json"
        _cleanup_output_folder(output_folder, final_output, final_script_output,
                               iou_output_path, alphawrap_path,
                               greedy_stl, greedy_py, greedy_iou_json)

    print(f"\n🎉 COMPLETED: {stl_name} in {total_duration:.1f}s ({total_duration/60:.1f} minutes)")
    if final_iou is not None:
        print(f"   Final IoU: {final_iou:.6f}")

    return


def _early_fallback(stl_id, original_stl_path, reference_gt_path, output_folder, start_time, reason):
    """With --exec-verify, a part whose analysis stops before the search still
    gets an executed, checked answer: the three whole-part section extrusions
    (section_extrude.py), judged like any exec-verify variant. Without this the
    part leaves no model and scores 0 whatever the search would have found."""
    import exec_verify
    import section_extrude
    print(f"\n🛟 EARLY FALLBACK ({reason}): executing whole-part section extrusions")
    record = {'chosen': None}
    try:
        mesh = section_extrude.normalize_mesh(trimesh.load(reference_gt_path, force='mesh'))
        cands = section_extrude.propose(mesh)
        fb = os.path.join(output_folder, 'early_fallback')
        os.makedirs(fb, exist_ok=True)
        progs = []
        for c in cands:
            path = os.path.join(fb, f"{c['kind']}.py")
            with open(path, 'w') as f:
                f.write('import cadquery as cq\n' + c['code'].replace('{N}', '0') + '\nresult = solid_gen_0\n')
            progs.append((c['kind'], path))
        if progs:
            record = exec_verify.verify(os.path.abspath(progs[0][1]), os.path.abspath(reference_gt_path),
                                        os.path.abspath(os.path.join(fb, 'exec_verify')), progs[1:])
    except Exception as e:  # noqa: BLE001
        record = {'chosen': None, 'error': f'{type(e).__name__}: {e}'}
    final_iou = 0.0
    if record.get('chosen'):
        import shutil
        shutil.copy2(record['program'], f"{output_folder}/best_greedy_parallel.py")  # exec_verify strips exports
        shutil.copy2(record['stl'], f"{output_folder}/best_greedy_parallel.stl")
        final_iou = record['variants'][record['chosen']]['iou_exec']
        print(f"   ✓ delivered '{record['chosen']}' (valid={record.get('chosen_valid')}, iou_exec={final_iou:.6f})")
    else:
        print(f"   ✗ no fallback builds: {record.get('error', '')}")
    record['early_fallback'] = reason
    log_event("exec_verify", stl=original_stl_path, record=record)
    with open(f"{output_folder}/final_iou.json", 'w') as f:
        json.dump({"final_iou": final_iou, "stl_id": stl_id, "ground_truth": original_stl_path,
                   "reconstruction": f"{output_folder}/best_greedy_parallel.stl", "num_iterations": 0,
                   "duration": time.time() - start_time, "exec_verify": record}, f, indent=2)


def _cleanup_output_folder(output_folder, *keep_paths):
    """Delete every file in `output_folder` (recursively) except the named
    artifacts. Removes JSONs, intermediate STLs/scripts, analysis caches —
    leaves only the final STL, .py, and final_iou.json."""
    keep_abs = {os.path.abspath(p) for p in keep_paths if p}
    try:
        for root, dirs, files in os.walk(output_folder, topdown=False):
            for name in files:
                p = os.path.abspath(os.path.join(root, name))
                if p in keep_abs:
                    continue
                try:
                    os.unlink(p)
                except Exception:
                    pass
            for name in dirs:
                d = os.path.join(root, name)
                try:
                    if not os.listdir(d):
                        os.rmdir(d)
                except Exception:
                    pass
    except Exception as e:
        print(f"⚠️  Cleanup failed: {e}")


def main():
    parser = argparse.ArgumentParser(
        description='CADFit pipeline — reconstruct every STL in a folder.',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument('input_folder',
                        help='Folder containing input STLs to reconstruct (non-recursive).')
    parser.add_argument('--output-folder', default=None,
                        help='Folder for per-STL outputs. Defaults to "<input>_runs/".')
    parser.add_argument('--alpha', type=float, default=0.01, help='Alpha for IoU computation')
    parser.add_argument('--over-threshold', type=float, default=0.02,
                        help='Volume threshold for over-reconstruction')
    parser.add_argument('--under-threshold', type=float, default=0.02,
                        help='Volume threshold for under-reconstruction')
    parser.add_argument('--max-iterations', type=int, default=1,
                        help='Max residual-refinement iterations')
    parser.add_argument('--skip-existing', action='store_true',
                        help='Skip STLs whose final_iou.json already exists')
    parser.add_argument('--start-from', type=str,
                        help='Skip STLs alphabetically before this filename')
    parser.add_argument('--limit', type=int, help='Process at most this many STLs')
    parser.add_argument('--fillet-chamfer', action='store_true',
                        help='Enable the per-iteration fillet/chamfer refinement step (off by default)')
    parser.add_argument('--gwn-repair', action='store_true',
                        help='Replace an open input mesh with its winding-number solid '
                             '(gwn_repair.py) before analysis, so the search targets the '
                             'solid the soup judge scores.')
    parser.add_argument('--keep-history', action='store_true',
                        help='Keep all intermediate files in the output folder. '
                             'By default, only the final STL, .py, and final_iou.json are kept.')
    parser.add_argument('--filter-sketches', action='store_true',
                        help='Run the DINOv2+MLP loop classifier between loop '
                             'extraction and translation/revolve analysis. '
                             'Drops loops the model judges unlikely to be useful '
                             'sketch primitives. Off by default. Downloads the '
                             'model from huggingface.co/ghadinehme/CADFit on '
                             'first use (~9 MB) and pulls DINOv2 ViT-L/14 weights '
                             '(~1.5 GB) via torch.hub.')
    parser.add_argument('--filter-threshold', type=float, default=None,
                        help='Override the classifier threshold (default: from '
                             'checkpoint, ~0.425).')
    parser.add_argument('--filter-model', default=None,
                        help='Path to a local model_mlp_med.pt. If omitted, '
                             'downloads from HuggingFace Hub.')
    parser.add_argument('--filter-norm', default=None,
                        help='Path to a local normalization.npz. If omitted, '
                             'downloads from HuggingFace Hub.')
    parser.add_argument('--candidate-ranking', action='store_true',
                        help='CADFit++: rank candidates with a kernel-free proxy IoU and only '
                             'evaluate the retained ones (see candidate_ranker.py).')
    parser.add_argument('--candidate-per-group', type=int, default=1,
                        help='Candidates kept per (type, sketch) group (default: 1).')
    parser.add_argument('--candidate-top-k', type=int, default=None,
                        help='Optional global candidate budget.')
    parser.add_argument('--candidate-keep-ratio', type=float, default=None,
                        help='Optional global candidate budget as a fraction of all candidates.')
    parser.add_argument('--candidate-drop-tau', type=float, default=None,
                        help='Drop whole groups whose best proxy IoU is below this value.')
    parser.add_argument('--fast-prune', action='store_true',
                        help='Output-preserving speedups inside greedy pruning (= --cache-volumes --persistent-pool).')
    parser.add_argument('--cache-volumes', action=argparse.BooleanOptionalAction, default=True,
                        help='Read candidate volumes from the STLs built during evaluation.')
    parser.add_argument('--persistent-pool', action=argparse.BooleanOptionalAction, default=True,
                        help='Reuse one worker pool across pruning removal iterations.')
    parser.add_argument('--fix-sketch-identity', action=argparse.BooleanOptionalAction, default=True,
                        help='Keep extrusion and revolve candidates apart in pruning.')
    parser.add_argument('--cache-solids', action=argparse.BooleanOptionalAction, default=True,
                        help='Build pruning subsets from the candidate STLs instead of re-running CadQuery '
                             '(requires --fix-sketch-identity).')
    parser.add_argument('--fix-iou-validity', action=argparse.BooleanOptionalAction, default=True,
                        help='Alpha-wrap meshes that are not genuine volumes before boolean IoU.')
    parser.add_argument('--fast-cd', action=argparse.BooleanOptionalAction, default=True,
                        help='Lossless speedup of the translation-analysis chamfer sweep.')
    parser.add_argument('--guard-refine', action=argparse.BooleanOptionalAction, default=True,
                        help='Only keep a residual cut/union if IoU against the ground truth does not drop '
                             '(stock applies them unconditionally).')
    parser.add_argument('--fix-slice-fallback', action=argparse.BooleanOptionalAction, default=True,
                        help='Fix the section fallback in extract_sketches/extract_planar_contours '
                             '(stock calls entity.discrete() without vertices and loses the slice).')
    parser.add_argument('--max-slice-loops', type=int, default=200,
                        help='Skip axis slices with more loops than this (resource guard; 0 = stock, unlimited).')
    parser.add_argument('--persistent-cq', action=argparse.BooleanOptionalAction, default=False,
                        help='Run generated CadQuery scripts in a long-lived interpreter per worker '
                             '(cq_worker.py) instead of a fresh python per candidate. Same scripts, same STLs.')
    parser.add_argument('--exact-union', action=argparse.BooleanOptionalAction, default=False,
                        help='Score greedy compositions by an exact manifold3d union of the cached '
                             'candidate solids instead of alpha-wrapping the concatenated compound.')
    parser.add_argument('--emit-splines', action=argparse.BooleanOptionalAction, default=False,
                        help='Emit fitted spline fragments in sketches (stock drops them).')
    parser.add_argument('--translation-max-points', type=int, default=0,
                        help='Subsample each loop to at most this many points for the translation '
                             'chamfer sweep (0 = all points, as stock).')
    parser.add_argument('--beam', type=int, default=0,
                        help='Beam search over add/cut compositions with this width, scored by exact IoU, '
                             'instead of greedy forward/backward (needs --exact-union; 0 = greedy).')
    parser.add_argument('--multistart', action=argparse.BooleanOptionalAction, default=False,
                        help='Run the greedy add/prune from several candidate orders (and without '
                             'loft/sweep) and keep the best by exact IoU. Needs --exact-union.')
    parser.add_argument('--cut-phase', action=argparse.BooleanOptionalAction, default=False,
                        help='After greedy add/prune, subtract candidate solids while IoU improves '
                             '(needs --exact-union and --cache-solids).')
    parser.add_argument('--section-extrude', action=argparse.BooleanOptionalAction, default=False,
                        help='CADFit++: add three whole-part section extrusions (mid-bbox section per axis, '
                             'extruded through the full extent; section_extrude.py) to the candidate pool. '
                             'Needs --fix-sketch-identity (default on).')
    parser.add_argument('--sweep-loft', action=argparse.BooleanOptionalAction, default=False,
                        help='Propose loft and sweep candidates by cross-section tracking '
                             '(analyze_sweep_loft.py). Needs --fix-sketch-identity (default on).')
    parser.add_argument('--event-slices', action=argparse.BooleanOptionalAction, default=False,
                        help='Slice between consecutive planar-face heights (every 2.5D layer) in '
                             'addition to the evenly spaced axis slices.')
    parser.add_argument('--detect-directions', action=argparse.BooleanOptionalAction, default=False,
                        help='Also slice along Gauss-map extrusion directions not covered by X/Y/Z or '
                             'planar caps (detect_directions.py).')
    parser.add_argument('--exec-verify', action=argparse.BooleanOptionalAction, default=False,
                        help='CADFit++: after search, execute the final program (and a variant with real '
                             'boolean fuse/cut instead of .add() compounds), judge each executed shape against '
                             'the target and deliver the best valid one (exec_verify.py).')
    parser.add_argument('--section-original', action=argparse.BooleanOptionalAction, default=False,
                        help='CADFit++: build section-extrusion proposals from the undecimated input, not '
                             'from the decimated copy (decimation tripled the thickness of thin plates).')
    parser.add_argument('--score-original', action=argparse.BooleanOptionalAction, default=False,
                        help='CADFit++: score the main greedy/beam search against the undecimated input.')
    parser.add_argument('--shared-fixes', action=argparse.BooleanOptionalAction, default=False,
                        help='CADFit++: the geometry fixes the agent skills already had, in the pipeline: '
                             'even-odd loop nesting, loops down to 1e-4 area (stock drops < 1e-3), revolve '
                             'profiles densified at the split. (The revolve-axis origin fix is default-on: '
                             'CADFIT_FIX_REVOLVE_ORIGIN=0 restores stock.)')
    parser.add_argument('--precise-extents', action=argparse.BooleanOptionalAction, default=False,
                        help='CADFit++: sweep each sketch only over the part extent along its normal, on a '
                             'finer grid for thin directions, and snap extrusion ends to the target\'s cap '
                             'planes (stock: [-2, 2] by 0.01, ends widened by one step).')
    parser.add_argument('--silhouette-trim', action=argparse.BooleanOptionalAction, default=False,
                        help='CADFit++: exec-verify also judges the best valid program intersected with the '
                             'prisms over the target\'s X/Y/Z silhouettes (removes material outside them).')
    parser.add_argument('--seed', type=int, default=None,
                        help='Seed for all analysis-stage sampling (default: unseeded, as stock).')
    args = parser.parse_args()

    # Flags forwarded to analyze_loop_translation.py (explicitly either way, so the
    # subprocess defaults never matter).
    analysis_args = ['--fast-cd' if args.fast_cd else '--no-fast-cd']
    if args.seed is not None:
        analysis_args += ['--seed', str(args.seed)]
        # Every analysis subprocess inherits this (planar sampling, entry subsampling).
        os.environ['CADFIT_SEED'] = str(args.seed)

    ANALYSIS_OPTS['detect_directions'] = args.detect_directions
    ANALYSIS_OPTS['event_slices'] = args.event_slices
    ANALYSIS_OPTS['sweep_loft'] = args.sweep_loft
    ANALYSIS_OPTS['section_extrude'] = args.section_extrude
    ANALYSIS_OPTS['section_original'] = args.section_original
    ANALYSIS_OPTS['score_original'] = args.score_original
    ANALYSIS_OPTS['exec_verify'] = args.exec_verify
    if args.shared_fixes:
        os.environ['CADFIT_EVEN_ODD'] = '1'
        os.environ['CADFIT_MIN_LOOP_AREA'] = '1e-4'
        os.environ['CADFIT_DENSIFY_REVOLVE_SPLIT'] = '1'
        os.environ['CADFIT_ARC_LINE_FALLBACK'] = '1'
    os.environ['CADFIT_PRECISE_EXTENTS'] = '1' if args.precise_extents else '0'
    os.environ['CADFIT_SIL_TRIM'] = '1' if args.silhouette_trim else '0'
    os.environ['CADFIT_SECTION_EXTRUDE'] = '1' if args.section_extrude else '0'
    os.environ['CADFIT_SWEEP_LOFT'] = '1' if args.sweep_loft else '0'
    os.environ['CADFIT_CUT_PHASE'] = '1' if args.cut_phase else '0'
    os.environ['CADFIT_MULTISTART'] = '1' if args.multistart else '0'
    os.environ['CADFIT_BEAM'] = str(args.beam)
    os.environ['CADFIT_TRANSLATION_MAXPTS'] = str(args.translation_max_points)
    # Inherited by every subprocess (greedy_search.py, refine passes, pool workers).
    os.environ['CADFIT_CQ_WORKER'] = '1' if args.persistent_cq else '0'
    os.environ['CADFIT_EMIT_SPLINES'] = '1' if args.emit_splines else '0'
    os.environ['CADFIT_EXACT_UNION'] = '1' if args.exact_union else '0'
    os.environ['CADFIT_FIX_SLICE_FALLBACK'] = '1' if args.fix_slice_fallback else '0'
    os.environ['CADFIT_MAX_SLICE_LOOPS'] = str(args.max_slice_loops)

    # Flags forwarded verbatim to greedy_search.py (main pass and refine passes).
    greedy_args = []
    if args.candidate_ranking:
        greedy_args += ['--candidate-ranking', '--candidate-per-group', str(args.candidate_per_group)]
        if args.candidate_top_k is not None:
            greedy_args += ['--candidate-top-k', str(args.candidate_top_k)]
        if args.candidate_keep_ratio is not None:
            greedy_args += ['--candidate-keep-ratio', str(args.candidate_keep_ratio)]
        if args.candidate_drop_tau is not None:
            greedy_args += ['--candidate-drop-tau', str(args.candidate_drop_tau)]
    if args.fast_prune:
        args.cache_volumes = args.persistent_pool = True
    for flag in ('cache_volumes', 'persistent_pool', 'cache_solids', 'fix_sketch_identity', 'fix_iou_validity'):
        greedy_args.append(('--' if getattr(args, flag) else '--no-') + flag.replace('_', '-'))
    if args.fix_iou_validity:
        # The final IoU checks in this process must use the same metric.
        os.environ["CADFIT_IOU_VALIDATE"] = "1"

    in_dir = args.input_folder.rstrip('/')
    if not os.path.isdir(in_dir):
        print(f"Input folder not found: {in_dir}")
        return 1
    out_dir = args.output_folder or f"{os.path.basename(in_dir)}_runs"
    os.makedirs(out_dir, exist_ok=True)

    stl_files = sorted(glob.glob(os.path.join(in_dir, "*.stl")))
    if not stl_files:
        print(f"No STL files found in {in_dir}/")
        return 1
    print(f"🔍 Found {len(stl_files)} STL files in {in_dir}/")
    print(f"📁 Output → {out_dir}/")

    if args.start_from:
        try:
            start_idx = [os.path.basename(f) for f in stl_files].index(args.start_from)
            stl_files = stl_files[start_idx:]
            print(f"Starting from {args.start_from} ({len(stl_files)} remaining)")
        except ValueError:
            print(f"Start file {args.start_from} not found in list")
            return 1

    if args.limit:
        stl_files = stl_files[:args.limit]
        print(f"Limited to {args.limit} files")

    successful, failed, failed_files = 0, 0, []
    overall_start_time = time.time()

    for i, stl_path in enumerate(stl_files, 1):
        stl_name = os.path.basename(stl_path)
        stl_id = os.path.splitext(stl_name)[0]
        final_iou_json = f"{out_dir}/{stl_id}/final_iou.json"

        if args.skip_existing and os.path.exists(final_iou_json):
            print(f"\n[{i}/{len(stl_files)}] ⏭️  SKIPPING {stl_name} (cached)")
            successful += 1
            continue

        print(f"\n{'='*80}")
        print(f"[{i}/{len(stl_files)}] Processing: {stl_name}")
        print(f"{'='*80}")

        try:
            process_single_stl(
                stl_path=stl_path,
                folder_name=out_dir,
                alpha=args.alpha,
                over_threshold=args.over_threshold,
                under_threshold=args.under_threshold,
                max_iterations=args.max_iterations,
                apply_fillet_chamfer=args.fillet_chamfer,
                keep_history=args.keep_history,
                filter_sketches=args.filter_sketches,
                filter_threshold=args.filter_threshold,
                filter_model_path=args.filter_model,
                filter_norm_path=args.filter_norm,
                greedy_args=greedy_args,
                analysis_args=analysis_args,
                gwn_repair=args.gwn_repair,
                guard_refine=args.guard_refine,
            )
            successful += 1
        except Exception as e:
            print(f"\n✗ EXCEPTION while processing {stl_name}: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
            failed_files.append(stl_name)

    total_duration = time.time() - overall_start_time
    print(f"\n{'='*80}\n🏁 FINAL SUMMARY\n{'='*80}")
    print(f"Total files: {len(stl_files)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Total time: {total_duration/60:.1f} minutes")
    if failed_files:
        print(f"\nFailed files:")
        for f in failed_files:
            print(f"  - {f}")
    print(f"\n🎯 SUCCESS RATE: {successful}/{len(stl_files)} "
          f"({100*successful/len(stl_files):.1f}%)")
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

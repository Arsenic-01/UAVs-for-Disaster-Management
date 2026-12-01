import os
import sys
import time
import json
import csv
import inspect
import numpy as np
from shapely.geometry import Polygon
from pyproj import Geod, Transformer
import matplotlib.pyplot as plt

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)
OUT_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(OUT_DIR, exist_ok=True)

GEOD = Geod(ellps="WGS84")
GRID_RES_DEG = 0.000065  # Configured NAD sweep resolution
CRUISE_SPEED_MPS = 5.0   # Realistic quadcopter survey speed (m/s)
TURN_PENALTY_SEC = 2.5   # Deceleration/yaw penalty per 90/180-deg turn

# Import repo modules
from path_planning import grid_based_sweep_coverage as gbsc
from path_planning import multiple_drone_sweep_coverage as mdsc

# 6 Diverse Test Polygons (bounded <= 3.5 ha so grid_res=0.000065 runs fast on CPU)
# Coordinates centered near (18.4636, 73.8682) in (lon, lat) format
BASE_LON, BASE_LAT = 73.8682, 18.4636
M_TO_DEG = 1.0 / 111320.0


def offset_poly(meters_xy):
    return [(BASE_LON + x * M_TO_DEG, BASE_LAT + y * M_TO_DEG) for x, y in meters_xy]


TEST_POLYGONS = {
    "P1_Square_100m": offset_poly([(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)]),
    "P2_Rectangle_180x100m": offset_poly([(0, 0), (180, 0), (180, 100), (0, 100), (0, 0)]),
    "P3_Trapezoid": offset_poly([(0, 0), (160, 0), (130, 110), (30, 110), (0, 0)]),
    "P4_Irregular_Pentagon": offset_poly([(0, 20), (90, 0), (160, 50), (120, 130), (20, 110), (0, 20)]),
    "P5_Narrow_Corridor": offset_poly([(0, 0), (220, 0), (220, 45), (0, 45), (0, 0)]),
    "P6_Concave_L_Shape": offset_poly([(0, 0), (140, 0), (140, 55), (60, 55), (60, 140), (0, 140), (0, 0)]),
}


def path_length_and_turns(px, py):
    """Calculate total geodesic path length (meters) and sharp turn count."""
    if len(px) < 2:
        return 0.0, 0
    total_m = 0.0
    turns = 0
    prev_vec = None
    for i in range(len(px) - 1):
        _, _, dist = GEOD.inv(px[i], py[i], px[i + 1], py[i + 1])
        total_m += dist
        vec = np.array([px[i + 1] - px[i], py[i + 1] - py[i]])
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
            if prev_vec is not None and np.dot(prev_vec, vec) < 0.7:
                turns += 1
            prev_vec = vec
    return total_m, turns


def polygon_area_m2(coords_lonlat):
    poly = Polygon(coords_lonlat)
    area, _ = GEOD.geometry_area_perimeter(poly)
    return abs(area)


def call_single_uav_planner(coords_lonlat, resolution=GRID_RES_DEG):
    ox = [c[0] for c in coords_lonlat]
    oy = [c[1] for c in coords_lonlat]
    return gbsc.planning(ox, oy, resolution)


def call_multi_uav_planner(coords_lonlat, resolution=GRID_RES_DEG):
    """Calls path_planning_multiple_drone(original_polygon) with a closed (lon, lat) list."""
    closed_poly = list(coords_lonlat)
    if closed_poly[0] != closed_poly[-1]:
        closed_poly.append(closed_poly[0])
    return "path_planning_multiple_drone", mdsc.path_planning_multiple_drone(closed_poly)


def extract_uav_paths(split_out, resolution=GRID_RES_DEG):
    """Converts [[[x, y], ...], [[x, y], ...]] into [(px1, py1), (px2, py2)]."""
    if not isinstance(split_out, (list, tuple)) or len(split_out) == 0:
        raise ValueError(f"Empty or invalid output from path_planning_multiple_drone: {type(split_out)}")

    normalized_paths = []
    for item in split_out:
        if isinstance(item, (list, tuple)) and len(item) > 0 and isinstance(item[0], (list, tuple)) and len(item[0]) == 2:
            px = [pt[0] for pt in item]
            py = [pt[1] for pt in item]
            normalized_paths.append((px, py))

    return normalized_paths, None

def run_benchmark():
    print("Functions in grid_based_sweep_coverage:", [n for n, _ in inspect.getmembers(gbsc, inspect.isfunction)])
    print("Functions in multiple_drone_sweep_coverage:", [n for n, _ in inspect.getmembers(mdsc, inspect.isfunction)])

    rows = []
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    axes = axes.flatten()

    for idx, (name, coords) in enumerate(TEST_POLYGONS.items()):
        ax = axes[idx]
        poly = Polygon(coords)
        area_m2 = polygon_area_m2(coords)
        print(f"\n--- Testing {name} (Area: {area_m2:.1f} m^2) ---")

        # 1) Single-UAV baseline
        t0 = time.perf_counter()
        px1, py1 = call_single_uav_planner(coords, GRID_RES_DEG)
        t_plan_1_ms = (time.perf_counter() - t0) * 1000.0
        len_1_m, turns_1 = path_length_and_turns(px1, py1)
        mission_1_s = (len_1_m / CRUISE_SPEED_MPS) + (turns_1 * TURN_PENALTY_SEC)

        # 2) Two-UAV partitioned planning
        status = "OK"
        t_plan_2_ms = 0.0
        len_uav1_m = len_uav2_m = mission_2_s = speedup = balance_ratio = overlap_m2 = 0.0
        uav_paths = []

        try:
                    t0 = time.perf_counter()
                    _, split_out = call_multi_uav_planner(coords, GRID_RES_DEG)
                    t_plan_2_ms = (time.perf_counter() - t0) * 1000.0

                    uav_paths, _ = extract_uav_paths(split_out, GRID_RES_DEG)

                    if len(uav_paths) >= 2:
                        len_uav1_m, turns_u1 = path_length_and_turns(uav_paths[0][0], uav_paths[0][1])
                        len_uav2_m, turns_u2 = path_length_and_turns(uav_paths[1][0], uav_paths[1][1])
                        t_u1 = (len_uav1_m / CRUISE_SPEED_MPS) + (turns_u1 * TURN_PENALTY_SEC)
                        t_u2 = (len_uav2_m / CRUISE_SPEED_MPS) + (turns_u2 * TURN_PENALTY_SEC)
                        mission_2_s = max(t_u1, t_u2)  # Parallel makespan
                        speedup = mission_1_s / mission_2_s if mission_2_s > 0 else 0.0
                        if len(uav_paths) > 2:
                            status = f"OK_MULTI({len(uav_paths)}_parts)"
                    else:
                        status = f"PARTIAL({len(uav_paths)}_parts_returned)"
        except Exception as e:
                    status = f"FAIL: {type(e).__name__}: {e}"
                    print(f"  [2-UAV NOTE] {status}")

        # Plot actual trajectories for paper figure
        bx, by = poly.exterior.xy
        ax.plot(bx, by, "k-", linewidth=1.8, label="Boundary")
        if len(uav_paths) == 2:
            ax.plot(uav_paths[0][0], uav_paths[0][1], "b-", linewidth=1.0, label="UAV 1")
            ax.plot(uav_paths[1][0], uav_paths[1][1], "r-", linewidth=1.0, label="UAV 2")
        else:
            ax.plot(px1, py1, "g--", linewidth=1.0, label="1-UAV Fallback")
        ax.set_title(f"{name}\n({area_m2/10000:.2f} ha | Speedup: {speedup:.2f}x)", fontsize=9)
        ax.set_aspect("equal", adjustable="datalim")
        ax.tick_params(labelsize=7)
        if idx == 0:
            ax.legend(fontsize=7, loc="upper right")

        row = {
            "polygon": name,
            "area_m2": round(area_m2, 1),
            "uav1_only_path_m": round(len_1_m, 1),
            "uav1_only_time_s": round(mission_1_s, 1),
            "uav1_plan_ms": round(t_plan_1_ms, 2),
            "dual_uav1_path_m": round(len_uav1_m, 1),
            "dual_uav2_path_m": round(len_uav2_m, 1),
            "dual_makespan_s": round(mission_2_s, 1),
            "speedup_ratio": round(speedup, 2),
            "area_balance_ratio": round(balance_ratio, 3),
            "overlap_m2": round(overlap_m2, 2),
            "dual_plan_ms": round(t_plan_2_ms, 2),
            "status": status,
        }
        rows.append(row)
        print(f"  1-UAV: {len_1_m:.1f} m ({mission_1_s:.1f} s) | 2-UAV Makespan: {mission_2_s:.1f} s | Speedup: {speedup:.2f}x")

    plt.tight_layout()
    fig_path = os.path.join(OUT_DIR, "03_fig_sweep_trajectories.png")
    plt.savefig(fig_path, dpi=300)
    plt.close()

    out_csv = os.path.join(OUT_DIR, "03_path_planning_results.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    print(f"\nSaved Figure -> {fig_path}")
    print(f"Saved CSV    -> {out_csv}")


if __name__ == "__main__":
    run_benchmark()
import os
import sys
import time
import csv
import math
import inspect
import numpy as np
from shapely.geometry import Polygon, LineString
from shapely.ops import split
from pyproj import Geod, Transformer
import matplotlib.pyplot as plt

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)
OUT_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(OUT_DIR, exist_ok=True)

GEOD = Geod(ellps="WGS84")
GRID_RES_DEG = 0.000065       # Configured NAD sweep resolution
CRUISE_SPEED_MPS = 5.0        # Estimated quadcopter survey speed (m/s)
TURN_PENALTY_SEC = 2.5        # Estimated turn/yaw overhead per significant direction change (s)
TURN_ANGLE_THRESHOLD_DEG = 35.0
PLANNING_ITERATIONS = 30

# Import repo sweep modules
from path_planning import grid_based_sweep_coverage as gbsc
from path_planning import multiple_drone_sweep_coverage as mdsc

# Coordinates centered near (18.4636, 73.8682) in (lon, lat) format
BASE_LON, BASE_LAT = 73.8682, 18.4636
M_TO_LAT = 1.0 / 110574.0
M_TO_LON = 1.0 / (111320.0 * math.cos(math.radians(BASE_LAT)))


def offset_poly(meters_xy):
    return [
        (BASE_LON + x * M_TO_LON, BASE_LAT + y * M_TO_LAT)
        for x, y in meters_xy
    ]


TEST_POLYGONS = {
    "P1_Square_100m": offset_poly([(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)]),
    "P2_Rectangle_180x100m": offset_poly([(0, 0), (180, 0), (180, 100), (0, 100), (0, 0)]),
    "P3_Trapezoid": offset_poly([(0, 0), (160, 0), (130, 110), (30, 110), (0, 0)]),
    "P4_Irregular_Pentagon": offset_poly([(0, 20), (90, 0), (160, 50), (120, 130), (20, 110), (0, 20)]),
    "P5_Narrow_Corridor": offset_poly([(0, 0), (220, 0), (220, 45), (0, 45), (0, 0)]),
    "P6_Concave_L_Shape": offset_poly([(0, 0), (140, 0), (140, 55), (60, 55), (60, 140), (0, 140), (0, 0)]),
}


def geodesic_area_m2(geom):
    if geom is None or geom.is_empty:
        return 0.0
    if geom.geom_type == "Polygon":
        area, _ = GEOD.geometry_area_perimeter(geom)
        return abs(float(area))
    if geom.geom_type in ("MultiPolygon", "GeometryCollection"):
        return sum(geodesic_area_m2(g) for g in geom.geoms)
    return 0.0


def path_length_and_turns(px, py):
    """Calculate geodesic path length (m) and significant turn count using geodesic azimuths."""
    if len(px) < 2:
        return 0.0, 0
    total_m = 0.0
    turns = 0
    prev_az = None

    for i in range(len(px) - 1):
        fwd_az, _, dist = GEOD.inv(px[i], py[i], px[i + 1], py[i + 1])
        if dist > 1e-6:
            total_m += float(dist)
            if prev_az is not None:
                diff = abs((fwd_az - prev_az + 180.0) % 360.0 - 180.0)
                if diff >= TURN_ANGLE_THRESHOLD_DEG:
                    turns += 1
            prev_az = fwd_az

    return total_m, turns


def compute_partition_metrics(coords_lonlat):
    """Reconstructs the extended-centerline split in EPSG:3857 and measures geodesic balance & overlap."""
    closed_poly = list(coords_lonlat)
    if closed_poly[0] != closed_poly[-1]:
        closed_poly.append(closed_poly[0])

    poly_4326 = Polygon(closed_poly)
    fwd = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    rev = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)

    pts_3857 = [fwd.transform(lon, lat) for lon, lat in closed_poly[:-1]]
    poly_3857 = Polygon(pts_3857)
    if not poly_3857.is_valid:
        poly_3857 = poly_3857.buffer(0)

    if not hasattr(mdsc, "extend_dividing_line"):
        return np.nan, np.nan

    # Estimate centerline bounds in EPSG:3857 via existing module helper if available
    try:
        from centerline.geometry import Centerline
        cl = Centerline(poly_3857, id=1, name="poly", valid=True)
        cl_geom = getattr(cl, "geometry", cl)
        minx, miny, maxx, maxy = cl_geom.bounds
        corners = list(poly_3857.envelope.exterior.coords)
        ext_line = mdsc.extend_dividing_line(minx, miny, maxx, maxy, corners)
        parts_3857 = [
            g for g in split(poly_3857, ext_line).geoms
            if g.geom_type == "Polygon" and g.is_valid and not g.is_empty and g.area > 0
        ]
        if len(parts_3857) == 2:
            p1_4326 = Polygon([rev.transform(x, y) for x, y in parts_3857[0].exterior.coords])
            p2_4326 = Polygon([rev.transform(x, y) for x, y in parts_3857[1].exterior.coords])
            a1 = geodesic_area_m2(p1_4326)
            a2 = geodesic_area_m2(p2_4326)
            balance = (min(a1, a2) / max(a1, a2)) if max(a1, a2) > 0 else np.nan
            inter = p1_4326.intersection(p2_4326)
            overlap = geodesic_area_m2(inter)
            return balance, overlap
    except Exception:
        pass

    return np.nan, np.nan


def call_single_uav_planner(coords_lonlat, resolution=GRID_RES_DEG):
    ox = [c[0] for c in coords_lonlat]
    oy = [c[1] for c in coords_lonlat]
    return gbsc.planning(ox, oy, resolution)


def call_multi_uav_planner(coords_lonlat, resolution=GRID_RES_DEG):
    closed_poly = list(coords_lonlat)
    if closed_poly[0] != closed_poly[-1]:
        closed_poly.append(closed_poly[0])
    return mdsc.path_planning_multiple_drone(closed_poly, resolution=resolution)


def extract_uav_paths(split_out):
    if not isinstance(split_out, (list, tuple)) or len(split_out) == 0:
        raise ValueError(f"Invalid output from path_planning_multiple_drone: {type(split_out)}")

    paths = []
    for item in split_out:
        if isinstance(item, (list, tuple)) and len(item) > 0 and isinstance(item[0], (list, tuple)) and len(item[0]) == 2:
            px = [pt[0] for pt in item]
            py = [pt[1] for pt in item]
            paths.append((px, py))
    return paths


def run_benchmark():
    print("Functions in grid_based_sweep_coverage:", [n for n, _ in inspect.getmembers(gbsc, inspect.isfunction)])
    print("Functions in multiple_drone_sweep_coverage:", [n for n, _ in inspect.getmembers(mdsc, inspect.isfunction)])

    rows = []
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    axes = axes.flatten()

    for idx, (name, coords) in enumerate(TEST_POLYGONS.items()):
        ax = axes[idx]
        poly = Polygon(coords)
        area_m2 = geodesic_area_m2(poly)
        print(f"\n--- Testing {name} (Geodesic Area: {area_m2:.1f} m^2) ---")

        # 1) Single-UAV baseline (repeated PLANNING_ITERATIONS for mean +/- std)
        px1, py1 = call_single_uav_planner(coords, GRID_RES_DEG)
        t1_samples = []
        for _ in range(PLANNING_ITERATIONS):
            t0 = time.perf_counter()
            call_single_uav_planner(coords, GRID_RES_DEG)
            t1_samples.append((time.perf_counter() - t0) * 1000.0)

        len_1_m, turns_1 = path_length_and_turns(px1, py1)
        mission_1_s = (len_1_m / CRUISE_SPEED_MPS) + (turns_1 * TURN_PENALTY_SEC)

        # 2) Two-UAV partitioned planning
        status = "OK"
        t2_samples = []
        len_uav1_m = len_uav2_m = mission_2_s = speedup = np.nan
        balance_ratio, overlap_m2 = compute_partition_metrics(coords)
        uav_paths = []

        try:
            split_out = call_multi_uav_planner(coords, GRID_RES_DEG)
            for _ in range(PLANNING_ITERATIONS):
                t0 = time.perf_counter()
                call_multi_uav_planner(coords, GRID_RES_DEG)
                t2_samples.append((time.perf_counter() - t0) * 1000.0)

            uav_paths = extract_uav_paths(split_out)
            if len(uav_paths) >= 2:
                len_uav1_m, turns_u1 = path_length_and_turns(uav_paths[0][0], uav_paths[0][1])
                len_uav2_m, turns_u2 = path_length_and_turns(uav_paths[1][0], uav_paths[1][1])
                t_u1 = (len_uav1_m / CRUISE_SPEED_MPS) + (turns_u1 * TURN_PENALTY_SEC)
                t_u2 = (len_uav2_m / CRUISE_SPEED_MPS) + (turns_u2 * TURN_PENALTY_SEC)
                mission_2_s = max(t_u1, t_u2)
                speedup = (mission_1_s / mission_2_s) if mission_2_s > 0 else np.nan
                if len(uav_paths) != 2:
                    status = f"WARN_{len(uav_paths)}_PARTS"
            else:
                status = f"FAIL_INSUFFICIENT_PARTS({len(uav_paths)})"
        except Exception as e:
            status = f"FAIL: {type(e).__name__}: {e}"
            print(f"  [2-UAV NOTE] {status}")

        bx, by = poly.exterior.xy
        ax.plot(bx, by, "k-", linewidth=1.8, label="Boundary")
        if len(uav_paths) >= 2:
            ax.plot(uav_paths[0][0], uav_paths[0][1], "b-", linewidth=1.0, label="UAV 1")
            ax.plot(uav_paths[1][0], uav_paths[1][1], "r-", linewidth=1.0, label="UAV 2")
        else:
            ax.plot(px1, py1, "g--", linewidth=1.0, label="1-UAV Fallback")

        spd_str = f"{speedup:.2f}x" if not np.isnan(speedup) else "N/A"
        ax.set_title(f"{name}\n({area_m2/10000:.2f} ha | Est. Speedup: {spd_str})", fontsize=9)
        ax.set_aspect("equal", adjustable="datalim")
        ax.tick_params(labelsize=7)
        if idx == 0:
            ax.legend(fontsize=7, loc="upper right")

        row = {
            "polygon": name,
            "area_m2": round(area_m2, 1),
            "uav1_only_path_m": round(len_1_m, 1),
            "uav1_only_turns": turns_1,
            "uav1_only_est_time_s": round(mission_1_s, 1),
            "uav1_plan_mean_ms": round(float(np.mean(t1_samples)), 2),
            "uav1_plan_std_ms": round(float(np.std(t1_samples)), 2),
            "dual_uav1_path_m": round(len_uav1_m, 1) if not np.isnan(len_uav1_m) else np.nan,
            "dual_uav2_path_m": round(len_uav2_m, 1) if not np.isnan(len_uav2_m) else np.nan,
            "dual_est_makespan_s": round(mission_2_s, 1) if not np.isnan(mission_2_s) else np.nan,
            "est_speedup_ratio": round(speedup, 2) if not np.isnan(speedup) else np.nan,
            "area_balance_ratio": round(balance_ratio, 4) if not np.isnan(balance_ratio) else np.nan,
            "partition_overlap_m2": round(overlap_m2, 4) if not np.isnan(overlap_m2) else np.nan,
            "dual_plan_mean_ms": round(float(np.mean(t2_samples)), 2) if t2_samples else np.nan,
            "dual_plan_std_ms": round(float(np.std(t2_samples)), 2) if t2_samples else np.nan,
            "status": status,
        }
        rows.append(row)
        print(
            f"  1-UAV: {len_1_m:.1f} m, {turns_1} turns ({mission_1_s:.1f} s) | "
            f"2-UAV Makespan: {mission_2_s:.1f} s | Speedup: {spd_str} | "
            f"Balance: {balance_ratio:.4f} | Overlap: {overlap_m2:.4f} m^2"
        )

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
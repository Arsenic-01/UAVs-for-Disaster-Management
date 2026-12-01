import os
import sys
import time
import json
import csv
import concurrent.futures
import pymysql
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)
OUT_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(OUT_DIR, exist_ok=True)

import config

# server.py runs over HTTPS when cert.pem / key.pem are present
GCS_BASE_URL = f"https://127.0.0.1:{config.FLASK_PORT}"
N_ITERATIONS = 100
BENCH_TAG = "BENCH_TEST_IMG"


def benchmark_mysql_write_read(n=N_ITERATIONS):
    conn = pymysql.connect(
        host="localhost",
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database="uav_for_disaster_management",
        autocommit=True,
    )
    insert_ms = []
    select_ms = []

    with conn.cursor() as cur:
        for i in range(n):
            t0 = time.perf_counter()
            cur.execute(
                "INSERT INTO people_location "
                "(date, time, latitude, longitude, total_people, captured_image_id, search_radius) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                ("2026-12-02", "12:00:00", "18.4636", "73.8682", 2, f"{BENCH_TAG}_{i}", "4.2"),
            )
            insert_ms.append((time.perf_counter() - t0) * 1000.0)

            t1 = time.perf_counter()
            cur.execute("SELECT * FROM people_location WHERE captured_image_id = %s", (f"{BENCH_TAG}_{i}",))
            _ = cur.fetchall()
            select_ms.append((time.perf_counter() - t1) * 1000.0)

        cur.execute("DELETE FROM people_location WHERE captured_image_id LIKE %s", (f"{BENCH_TAG}%",))
    conn.close()

    return {
        "iterations": n,
        "mysql_insert_mean_ms": round(sum(insert_ms) / len(insert_ms), 3),
        "mysql_insert_p95_ms": round(sorted(insert_ms)[int(0.95 * n)], 3),
        "mysql_select_mean_ms": round(sum(select_ms) / len(select_ms), 3),
        "mysql_select_p95_ms": round(sorted(select_ms)[int(0.95 * n)], 3),
    }


def hit_endpoint(url):
    t0 = time.perf_counter()
    try:
        r = requests.get(url, timeout=5, verify=False)
        return (time.perf_counter() - t0) * 1000.0, r.status_code
    except Exception:
        return (time.perf_counter() - t0) * 1000.0, 0


def benchmark_gcs_endpoints(endpoints, concurrency_levels=(1, 2, 4), n_req=60):
    results = []
    for ep in endpoints:
        url = f"{GCS_BASE_URL}{ep}"
        sample_resp = requests.get(url, timeout=5, verify=False)
        print(f"[PROBE] {url} -> HTTP {sample_resp.status_code}")

        for workers in concurrency_levels:
            latencies = []
            ok_count = 0
            t_start = time.perf_counter()
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(hit_endpoint, url) for _ in range(n_req)]
                for f in concurrent.futures.as_completed(futs):
                    ms, code = f.result()
                    latencies.append(ms)
                    if 200 <= code < 400:
                        ok_count += 1
            total_s = time.perf_counter() - t_start
            latencies.sort()
            results.append({
                "endpoint": ep,
                "concurrent_clients": workers,
                "requests": n_req,
                "success_rate_pct": round((ok_count / n_req) * 100.0, 1),
                "mean_ms": round(sum(latencies) / len(latencies), 2),
                "p95_ms": round(latencies[int(0.95 * len(latencies)) - 1], 2),
                "req_per_sec": round(n_req / max(total_s, 1e-6), 2),
            })
            print(f"  {ep:30s} | workers={workers} | ok={ok_count}/{n_req} | mean={results[-1]['mean_ms']} ms")
    return results


if __name__ == "__main__":
    print("=== [4A] Benchmarking MySQL Storage Layer ===")
    db_stats = benchmark_mysql_write_read()
    print(" ", db_stats)

    print("\n=== [4B] Benchmarking Live Flask GCS Endpoints ===")
    test_endpoints = [
        "/",
        "/preflight_checks",
        "/api/people_location",
        "/api/fire_location",
        "/api/flood_location",
    ]
    api_stats = benchmark_gcs_endpoints(test_endpoints)

    report = {"mysql_benchmark": db_stats, "gcs_api_benchmark": api_stats}
    out_json = os.path.join(OUT_DIR, "04_gcs_system_results.json")
    with open(out_json, "w") as f:
        json.dump(report, f, indent=2)

    out_csv = os.path.join(OUT_DIR, "04_gcs_api_concurrency.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=api_stats[0].keys())
        w.writeheader()
        w.writerows(api_stats)

    print(f"\nSaved JSON -> {out_json}")
    print(f"Saved CSV  -> {out_csv}")
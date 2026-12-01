import os
import sys
import time
import json
import csv
import cv2
import numpy as np
import tensorflow as tf

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(OUT_DIR, exist_ok=True)

# Constants from config.py
SENSOR_WIDTH = 2.74        # mm
CAMERA_FOCAL_LENGTH = 3.6  # mm
AVERAGE_PERSON_WIDTH = 22  # inches
INCHES_PER_METER = 39.3701

# Smart limits
MAX_FRAMES = 300           # ~15 seconds at 20 FPS
FRAME_SKIPS = [1, 3, 5, 10]
CONF_THRESHOLDS = [0.3, 0.5, 0.7]
DEDUP_WINDOW_SEC = 5.0     # Suppress repeat alerts within 5 s in same location


def load_frozen_graph(pb_path):
    detection_graph = tf.compat.v1.Graph()
    with detection_graph.as_default():
        od_graph_def = tf.compat.v1.GraphDef()
        with tf.io.gfile.GFile(pb_path, "rb") as fid:
            od_graph_def.ParseFromString(fid.read())
            tf.compat.v1.import_graph_def(od_graph_def, name="")
    return detection_graph


def estimate_distances(xmin, xmax, img_width):
    f_p = (CAMERA_FOCAL_LENGTH * img_width) / SENSOR_WIDTH
    bw_corrected = max((xmax - xmin) * img_width, 1.0)
    bw_uncorrected = max(xmax * img_width, 1.0)
    dist_corrected_m = (AVERAGE_PERSON_WIDTH * f_p / bw_corrected) / INCHES_PER_METER
    dist_uncorrected_m = (AVERAGE_PERSON_WIDTH * f_p / bw_uncorrected) / INCHES_PER_METER
    return dist_corrected_m, dist_uncorrected_m


def run_ablation(video_filename="accident.mp4"):
    pb_path = os.path.join(BASE_DIR, "model", "frozen_inference_graph.pb")
    video_path = os.path.join(BASE_DIR, video_filename)
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    # Pre-load bounded frames into memory for fair apples-to-apples ablation
    cap = cv2.VideoCapture(video_path)
    video_fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    frames = []
    while len(frames) < MAX_FRAMES:
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(frame)
    cap.release()
    img_h, img_w = frames[0].shape[:2]
    print(f"Loaded {len(frames)} frames ({img_w}x{img_h} @ {video_fps:.1f} FPS) from {video_filename}")

    graph = load_frozen_graph(pb_path)
    frame_outputs = []  # Run inference once on all MAX_FRAMES, then evaluate ablations cleanly

    with graph.as_default():
        with tf.compat.v1.Session(graph=graph) as sess:
            image_tensor = graph.get_tensor_by_name("image_tensor:0")
            boxes_t = graph.get_tensor_by_name("detection_boxes:0")
            scores_t = graph.get_tensor_by_name("detection_scores:0")
            classes_t = graph.get_tensor_by_name("detection_classes:0")

            # Warmup
            _ = sess.run([boxes_t, scores_t, classes_t],
                         feed_dict={image_tensor: np.expand_dims(frames[0], 0)})

            for idx, frame in enumerate(frames):
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                t0 = time.perf_counter()
                boxes, scores, classes = sess.run(
                    [boxes_t, scores_t, classes_t],
                    feed_dict={image_tensor: np.expand_dims(rgb, 0)},
                )
                dt_ms = (time.perf_counter() - t0) * 1000.0
                frame_outputs.append({
                    "frame_idx": idx,
                    "timestamp_s": idx / video_fps,
                    "infer_ms": dt_ms,
                    "boxes": boxes[0],
                    "scores": scores[0],
                    "classes": classes[0],
                })
                if (idx + 1) % 50 == 0:
                    print(f"  Processed {idx + 1}/{len(frames)} frames (last={dt_ms:.1f} ms)")

    # 1) Confidence threshold ablation (at skip=5, NAD default)
    conf_ablation = []
    for tau in CONF_THRESHOLDS:
        sampled = frame_outputs[::5]
        total_dets = 0
        positive_frames = 0
        for rec in sampled:
            mask = (rec["classes"] == 1) & (rec["scores"] > tau)
            cnt = int(np.sum(mask))
            total_dets += cnt
            if cnt > 0:
                positive_frames += 1
        conf_ablation.append({
            "confidence_threshold": tau,
            "frames_inspected": len(sampled),
            "frames_with_person": positive_frames,
            "total_person_detections": total_dets,
            "avg_persons_per_positive_frame": round(total_dets / max(positive_frames, 1), 2),
        })

    # 2) Frame-skip interval ablation (at conf > 0.5) + Deduplication impact
    skip_ablation = []
    baseline_positive_windows = set()
    for rec in frame_outputs:
        if np.any((rec["classes"] == 1) & (rec["scores"] > 0.5)):
            baseline_positive_windows.add(int(rec["timestamp_s"]))  # 1-second event buckets

    for k in FRAME_SKIPS:
        sampled = frame_outputs[::k]
        total_infer_s = sum(r["infer_ms"] for r in sampled) / 1000.0
        effective_fps = len(frames) / max(total_infer_s, 1e-6)
        raw_alerts = 0
        dedup_alerts = 0
        last_alert_t = -1e9
        detected_windows = set()

        for rec in sampled:
            mask = (rec["classes"] == 1) & (rec["scores"] > 0.5)
            if np.any(mask):
                raw_alerts += 1
                detected_windows.add(int(rec["timestamp_s"]))
                if (rec["timestamp_s"] - last_alert_t) >= DEDUP_WINDOW_SEC:
                    dedup_alerts += 1
                    last_alert_t = rec["timestamp_s"]

        event_recall = (len(detected_windows) / len(baseline_positive_windows)) if baseline_positive_windows else 1.0
        dup_reduction = (1.0 - dedup_alerts / raw_alerts) * 100.0 if raw_alerts > 0 else 0.0

        skip_ablation.append({
            "frame_skip_k": k,
            "frames_inferred": len(sampled),
            "mean_infer_ms": round(float(np.mean([r["infer_ms"] for r in sampled])), 2),
            "effective_stream_fps": round(effective_fps, 2),
            "event_recall_vs_k1": round(event_recall, 4),
            "raw_db_alerts": raw_alerts,
            "dedup_db_alerts": dedup_alerts,
            "duplicate_reduction_pct": round(dup_reduction, 2),
        })

    # 3) Distance estimation error analysis (uncorrected x_max vs corrected x_max - x_min)
    dist_pairs = []
    for rec in frame_outputs[::5]:
        mask = (rec["classes"] == 1) & (rec["scores"] > 0.5)
        for box in rec["boxes"][mask]:
            _, xmin, _, xmax = box
            d_corr, d_raw = estimate_distances(xmin, xmax, img_w)
            rel_err_pct = abs(d_raw - d_corr) / max(d_corr, 1e-6) * 100.0
            dist_pairs.append((d_corr, d_raw, rel_err_pct))

    dist_summary = {}
    if dist_pairs:
        corr_arr = np.array([p[0] for p in dist_pairs])
        raw_arr = np.array([p[1] for p in dist_pairs])
        err_arr = np.array([p[2] for p in dist_pairs])
        dist_summary = {
            "samples": len(dist_pairs),
            "corrected_mean_m": round(float(np.mean(corr_arr)), 2),
            "uncorrected_mean_m": round(float(np.mean(raw_arr)), 2),
            "mean_abs_discrepancy_m": round(float(np.mean(np.abs(corr_arr - raw_arr))), 2),
            "mean_relative_error_pct": round(float(np.mean(err_arr)), 2),
        }

    report = {
        "video": video_filename,
        "frames_total": len(frames),
        "confidence_ablation": conf_ablation,
        "frame_skip_and_dedup_ablation": skip_ablation,
        "distance_formula_analysis": dist_summary,
    }

    out_json = os.path.join(OUT_DIR, "02_person_ablation_results.json")
    with open(out_json, "w") as f:
        json.dump(report, f, indent=2)

    out_csv = os.path.join(OUT_DIR, "02_frame_skip_ablation.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=skip_ablation[0].keys())
        w.writeheader()
        w.writerows(skip_ablation)

    print(f"\nSaved JSON -> {out_json}")
    print(f"Saved CSV  -> {out_csv}")


if __name__ == "__main__":
    vid = sys.argv[1] if len(sys.argv) > 1 else "accident.mp4"
    run_ablation(vid)
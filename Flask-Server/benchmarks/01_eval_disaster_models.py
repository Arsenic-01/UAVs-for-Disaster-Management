import os
import gc
import time
import json
import csv
import cv2
import numpy as np
import tensorflow as tf

# --- SMART LIMITS & CONFIG ---
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(OUT_DIR, exist_ok=True)

MAX_FRAMES_PER_VIDEO = 150  # Evenly sampled across full video duration
WARMUP_RUNS = 5

# Ground-truth video mapping (expected label -> filename in Flask-Server/)
VIDEO_SOURCES = {
    "fire": "fire.mp4",
    "flood": "flood.mp4",
    "traffic_incident": "accident.mp4",
    "collapsed_building": "collapsed.mp4",
    "normal_control": "survey_footage.mp4",
}

# IMPORTANT: Verify this exact index order against your routes.py prediction branch!
# Run once and inspect "raw_index_distribution" in the output JSON to confirm alignment.
CLASS_INDEX_MAP = {
    0: "collapsed_building",
    1: "fire",
    2: "flood",
    3: "traffic_incident",
    4: "normal",
}


def sample_video_frames(video_path, max_frames=150):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {video_path}")
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    n_samples = min(max_frames, total_frames) if total_frames > 0 else max_frames
    indices = np.linspace(0, max(total_frames - 1, 0), n_samples, dtype=int)

    frames = []
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
        ret, frame = cap.read()
        if ret:
            frames.append(frame)
    cap.release()
    return frames, total_frames, fps


def preprocess_disaster_frame(frame, target_size=(240, 240)):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, target_size)
    arr = (resized.astype(np.float32) / 127.5) - 1.0
    return np.expand_dims(arr, axis=0)


def compute_multiclass_metrics(y_true, y_pred, labels):
    matrix = {t: {p: 0 for p in labels} for t in labels}
    for t, p in zip(y_true, y_pred):
        if t in matrix and p in matrix[t]:
            matrix[t][p] += 1

    per_class = {}
    total_correct = 0
    total_samples = len(y_true)

    for lbl in labels:
        tp = matrix[lbl][lbl]
        fp = sum(matrix[t][lbl] for t in labels if t != lbl)
        fn = sum(matrix[lbl][p] for p in labels if p != lbl)
        total_correct += tp

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        per_class[lbl] = {
            "TP": tp, "FP": fp, "FN": fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }

    overall_acc = total_correct / total_samples if total_samples > 0 else 0.0
    macro_f1 = float(np.mean([v["f1"] for v in per_class.values()]))
    return {
        "overall_accuracy": round(overall_acc, 4),
        "macro_f1": round(macro_f1, 4),
        "per_class": per_class,
        "confusion_matrix": matrix,
    }


def benchmark_disaster_classifier():
    print("\n=== [1A] Benchmarking disaster_detection.h5 ===")
    model_path = os.path.join(BASE_DIR, "model", "disaster_detection.h5")
    model = tf.keras.models.load_model(model_path, compile=False)

    in_h = model.input_shape[1] or 240
    in_w = model.input_shape[2] or 240
    print(f"Loaded model | Input: {model.input_shape} | Output: {model.output_shape}")

    # Warmup
    dummy = np.zeros((1, in_h, in_w, 3), dtype=np.float32)
    for _ in range(WARMUP_RUNS):
        _ = model.predict(dummy, verbose=0)

    y_true, y_pred = [], []
    latencies_ms = []
    raw_index_dist = {}
    normal_confidences = []

    for label, filename in VIDEO_SOURCES.items():
        vpath = os.path.join(BASE_DIR, filename)
        if not os.path.exists(vpath):
            print(f"  [SKIP] Missing video: {vpath}")
            continue

        frames, total_f, fps = sample_video_frames(vpath, MAX_FRAMES_PER_VIDEO)
        idx_counts = {}

        for frame in frames:
            t0 = time.perf_counter()
            inp = preprocess_disaster_frame(frame, (in_w, in_h))
            probs = model.predict(inp, verbose=0)[0]
            dt_ms = (time.perf_counter() - t0) * 1000.0

            pred_idx = int(np.argmax(probs))
            pred_conf = float(np.max(probs))
            latencies_ms.append(dt_ms)
            idx_counts[pred_idx] = idx_counts.get(pred_idx, 0) + 1

            if label == "normal_control":
                normal_confidences.append((pred_idx, pred_conf))
            else:
                y_true.append(label)
                y_pred.append(CLASS_INDEX_MAP.get(pred_idx, f"class_{pred_idx}"))

        raw_index_dist[label] = idx_counts
        print(f"  {filename:20s} ({len(frames)}/{total_f} frames) -> raw predicted indices: {idx_counts}")

    labels = list(CLASS_INDEX_MAP.values())
    metrics = compute_multiclass_metrics(y_true, y_pred, labels)

    # Evaluate false-alarm behavior on normal forest footage across confidence gates
    normal_fpr = {}
    if normal_confidences:
        for gate in [0.5, 0.7, 0.85, 0.9]:
            flagged = sum(1 for _, c in normal_confidences if c >= gate)
            normal_fpr[f"conf_ge_{gate}"] = round(flagged / len(normal_confidences), 4)

    summary = {
        "model": "disaster_detection.h5",
        "input_size": [in_h, in_w],
        "frames_evaluated_disaster": len(y_true),
        "frames_evaluated_normal": len(normal_confidences),
        "latency_ms_mean": round(float(np.mean(latencies_ms)), 2),
        "latency_ms_std": round(float(np.std(latencies_ms)), 2),
        "latency_ms_p95": round(float(np.percentile(latencies_ms, 95)), 2),
        "throughput_fps": round(1000.0 / float(np.mean(latencies_ms)), 2),
        "raw_index_distribution": raw_index_dist,
        "metrics": metrics,
        "normal_control_false_alarm_rate": normal_fpr,
    }

    del model
    tf.keras.backend.clear_session()
    gc.collect()
    return summary


def benchmark_fire_model():
    print("\n=== [1B] Benchmarking fire_detection.model ===")
    model_dir = os.path.join(BASE_DIR, "model", "fire_detection.model")
    if not os.path.exists(model_dir):
        print("  [SKIP] fire_detection.model not found.")
        return {}

    model = tf.keras.models.load_model(model_dir, compile=False)
    in_h = model.input_shape[1] or 128
    in_w = model.input_shape[2] or 128
    print(f"Loaded SavedModel | Input: {model.input_shape} | Output: {model.output_shape}")

    dummy = np.zeros((1, in_h, in_w, 3), dtype=np.float32)
    for _ in range(WARMUP_RUNS):
        _ = model.predict(dummy, verbose=0)

    # Positive: fire.mp4 | Negatives: flood.mp4, survey_footage.mp4
    eval_sets = [
        ("fire", "fire.mp4"),
        ("non_fire", "flood.mp4"),
        ("non_fire", "survey_footage.mp4"),
    ]
    latencies_ms = []
    raw_dist = {}
    records = []

    for gt, fname in eval_sets:
        vpath = os.path.join(BASE_DIR, fname)
        if not os.path.exists(vpath):
            continue
        frames, _, _ = sample_video_frames(vpath, MAX_FRAMES_PER_VIDEO)
        counts = {}
        for frame in frames:
            t0 = time.perf_counter()
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            resized = cv2.resize(rgb, (in_w, in_h)).astype(np.float32) / 255.0
            probs = model.predict(np.expand_dims(resized, 0), verbose=0)[0]
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            pred_idx = int(np.argmax(probs)) if probs.ndim > 0 and len(probs) > 1 else int(probs[0] > 0.5)
            counts[pred_idx] = counts.get(pred_idx, 0) + 1
            records.append((gt, pred_idx, float(np.max(probs))))
        raw_dist[fname] = counts
        print(f"  {fname:20s} ({len(frames)} frames) -> raw predicted indices: {counts}")

    del model
    tf.keras.backend.clear_session()
    gc.collect()
    return {
        "model": "fire_detection.model",
        "input_size": [in_h, in_w],
        "latency_ms_mean": round(float(np.mean(latencies_ms)), 2) if latencies_ms else 0,
        "latency_ms_p95": round(float(np.percentile(latencies_ms, 95)), 2) if latencies_ms else 0,
        "raw_index_distribution": raw_dist,
        "total_frames": len(records),
    }


if __name__ == "__main__":
    results = {
        "disaster_classifier": benchmark_disaster_classifier(),
        "fire_detector": benchmark_fire_model(),
    }
    out_json = os.path.join(OUT_DIR, "01_disaster_model_results.json")
    with open(out_json, "w") as f:
        json.dump(results, f, indent=2)

    # Export clean CSV table for paper Section IV
    out_csv = os.path.join(OUT_DIR, "01_disaster_per_class_table.csv")
    per_class = results["disaster_classifier"]["metrics"]["per_class"]
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Class", "TP", "FP", "FN", "Precision", "Recall", "F1"])
        for cls, vals in per_class.items():
            w.writerow([cls, vals["TP"], vals["FP"], vals["FN"], vals["precision"], vals["recall"], vals["f1"]])

    print(f"\nSaved JSON -> {out_json}")
    print(f"Saved CSV  -> {out_csv}")
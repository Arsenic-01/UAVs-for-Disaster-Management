import os
import json
import time
import random
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV2

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
tf.random.set_seed(SEED)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FLASK_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
AIDER_ROOT = os.path.join(FLASK_DIR, "AIDER")
OUT_MODEL_PATH = os.path.join(SCRIPT_DIR, "disaster_detection_v2.h5")
OUT_REPORT_PATH = os.path.join(FLASK_DIR, "benchmarks", "results", "05_aider_v2_results.json")

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
HEAD_EPOCHS = 5
FINE_EPOCHS = 10
FINE_TUNE_AT = -25
CLASS_WEIGHT_POWER = 0.5  # Smoothed inverse-frequency weighting
LABEL_SMOOTHING = 0.05
VALID_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

FOLDER_TO_LABEL = {
    "collapsed_building": "collapsed_building",
    "fire": "fire",
    "flooded_areas": "flood",
    "normal": "normal",
    "traffic_incident": "traffic_incident",
}


def find_class_folders(root_dir):
    expected_folders = set(FOLDER_TO_LABEL.keys())
    for curr, dirs, _ in os.walk(root_dir):
        if expected_folders.issubset(set(dirs)):
            ordered_folders = sorted(list(expected_folders))
            ordered_labels = [FOLDER_TO_LABEL[f] for f in ordered_folders]
            return curr, ordered_folders, ordered_labels
    raise FileNotFoundError(f"Could not find {sorted(list(expected_folders))} under {root_dir}")


def collect_samples(data_dir, ordered_folders):
    paths, labels = [], []
    for idx, folder_name in enumerate(ordered_folders):
        cls_dir = os.path.join(data_dir, folder_name)
        for fname in sorted(os.listdir(cls_dir)):
            ext = os.path.splitext(fname)[1].lower()
            if ext in VALID_EXTS:
                paths.append(os.path.join(cls_dir, fname))
                labels.append(idx)
    return np.array(paths), np.array(labels, dtype=np.int32)


def stratified_split_indices(labels, test_size=0.30, seed=42):
    rng = np.random.default_rng(seed)
    train_idx, test_idx = [], []
    for cls in np.unique(labels):
        cls_idx = np.flatnonzero(labels == cls)
        perm = rng.permutation(cls_idx)
        n_test = max(1, int(round(len(perm) * test_size)))
        test_idx.append(perm[:n_test])
        train_idx.append(perm[n_test:])
    return np.concatenate(train_idx), np.concatenate(test_idx)


def make_dataset(paths, labels, training=False, augment=False):
    ds = tf.data.Dataset.from_tensor_slices((paths, labels))
    if training:
        ds = ds.shuffle(buffer_size=len(paths), seed=SEED, reshuffle_each_iteration=True)

    def _load(p, y):
        raw = tf.io.read_file(p)
        img = tf.image.decode_image(raw, channels=3, expand_animations=False)
        img = tf.image.resize(img, IMG_SIZE)
        img = tf.cast(img, tf.float32)
        if training and augment:
            img = tf.image.random_flip_left_right(img, seed=SEED)
            img = tf.image.random_brightness(img, max_delta=0.12, seed=SEED)
            img = tf.image.random_contrast(img, lower=0.85, upper=1.15, seed=SEED)
        # MobileNetV2 preprocessing in TF 2.5: RGB scaled to [-1, 1]
        img = (img / 127.5) - 1.0
        return img, tf.one_hot(y, depth=5)

    ds = ds.map(_load, num_parallel_calls=tf.data.AUTOTUNE)
    ds = ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    return ds


def compute_metrics(y_true, y_pred, num_classes=5):
    acc = float(np.mean(y_true == y_pred))
    prec_c = np.zeros(num_classes)
    rec_c = np.zeros(num_classes)
    f1_c = np.zeros(num_classes)
    sup_c = np.zeros(num_classes, dtype=int)

    for c in range(num_classes):
        tp = int(np.sum((y_true == c) & (y_pred == c)))
        fp = int(np.sum((y_true != c) & (y_pred == c)))
        fn = int(np.sum((y_true == c) & (y_pred != c)))
        sup = int(np.sum(y_true == c))
        sup_c[c] = sup
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        prec_c[c], rec_c[c], f1_c[c] = p, r, f1

    macro_f1 = float(np.mean(f1_c))
    weighted_f1 = float(np.sum(f1_c * sup_c) / max(np.sum(sup_c), 1))
    return acc, prec_c, rec_c, f1_c, sup_c, macro_f1, weighted_f1


def build_mobilenetv2(num_classes=5):
    inputs = layers.Input(shape=(IMG_SIZE[0], IMG_SIZE[1], 3))
    base = MobileNetV2(
        include_top=False,
        weights="imagenet",
        input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3),
    )
    base.trainable = False
    x = base(inputs, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(num_classes, activation="softmax")(x)
    model = models.Model(inputs, outputs, name="NAD_MobileNetV2")
    return model, base


def main():
    data_dir, ordered_folders, classes = find_class_folders(AIDER_ROOT)
    paths, labels = collect_samples(data_dir, ordered_folders)
    print(f"Found {len(paths)} images across {classes} in {data_dir}")

    train_idx, temp_idx = stratified_split_indices(labels, test_size=0.30, seed=SEED)
    val_rel, test_rel = stratified_split_indices(labels[temp_idx], test_size=0.50, seed=SEED)
    val_idx, test_idx = temp_idx[val_rel], temp_idx[test_rel]

    train_p, train_y = paths[train_idx], labels[train_idx]
    val_p, val_y = paths[val_idx], labels[val_idx]
    test_p, test_y = paths[test_idx], labels[test_idx]

    counts = np.bincount(train_y, minlength=len(classes))
    total_train = float(len(train_y))
    raw_weights = [total_train / (len(classes) * max(counts[i], 1)) for i in range(len(classes))]
    smoothed = [w ** CLASS_WEIGHT_POWER for w in raw_weights]
    mean_s = float(np.mean(smoothed))
    class_weights = {i: float(w / mean_s) for i, w in enumerate(smoothed)}

    print("Train class counts:", dict(zip(classes, counts.tolist())))
    print("Smoothed class weights:", {classes[k]: round(v, 3) for k, v in class_weights.items()})

    train_ds = make_dataset(train_p, train_y, training=True, augment=True)
    val_ds = make_dataset(val_p, val_y, training=False, augment=False)
    test_ds = make_dataset(test_p, test_y, training=False, augment=False)

    loss_fn = tf.keras.losses.CategoricalCrossentropy(label_smoothing=LABEL_SMOOTHING)
    model, base = build_mobilenetv2(num_classes=len(classes))

    print("\n--- Stage 1: Training classification head ---")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss=loss_fn,
        metrics=["accuracy"],
    )
    model.fit(train_ds, validation_data=val_ds, epochs=HEAD_EPOCHS, class_weight=class_weights, verbose=1)

    print("\n--- Stage 2: Fine-tuning top layers of MobileNetV2 ---")
    base.trainable = True
    for layer in base.layers[:FINE_TUNE_AT]:
        layer.trainable = False

    callbacks = [
        tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True),
        tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6),
    ]
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4),
        loss=loss_fn,
        metrics=["accuracy"],
    )
    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=FINE_EPOCHS,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1,
    )

    val_probs, val_true = [], []
    for vx, vy in val_ds:
        val_probs.append(model.predict(vx, verbose=0))
        val_true.append(np.argmax(vy.numpy(), axis=1))
    val_pred = np.argmax(np.vstack(val_probs), axis=1)
    val_true = np.concatenate(val_true)
    val_acc, _, _, _, _, val_macro_f1, _ = compute_metrics(val_true, val_pred, len(classes))

    test_probs, test_true, latencies_ms = [], [], []
    for tx, ty in test_ds:
        t0 = time.perf_counter()
        probs = model.predict(tx, verbose=0)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        n_imgs = tx.shape[0]
        latencies_ms.extend([elapsed_ms / n_imgs] * n_imgs)
        test_probs.append(probs)
        test_true.append(np.argmax(ty.numpy(), axis=1))

    y_pred = np.argmax(np.vstack(test_probs), axis=1)
    y_true = np.concatenate(test_true)
    acc, prec_c, rec_c, f1_c, sup_c, macro_f1, weighted_f1 = compute_metrics(y_true, y_pred, len(classes))

    print(f"\n[MobileNetV2 v2] Val Acc: {val_acc*100:.2f}%, Val Macro-F1: {val_macro_f1*100:.2f}%")
    print(f"[MobileNetV2 v2] Test Acc: {acc*100:.2f}%, Macro-F1: {macro_f1*100:.2f}%, Weighted-F1: {weighted_f1*100:.2f}%")
    print(f"[MobileNetV2 v2] Mean Latency: {np.mean(latencies_ms):.2f} ms (p95: {np.percentile(latencies_ms, 95):.2f} ms)")

    per_class = {}
    for i, c in enumerate(classes):
        print(
            f"  {c:20s} | sup={sup_c[i]:4d} | P={prec_c[i]*100:6.2f}% | "
            f"R={rec_c[i]*100:6.2f}% | F1={f1_c[i]*100:6.2f}%"
        )
        per_class[c] = {
            "support": int(sup_c[i]),
            "precision_pct": round(float(prec_c[i] * 100.0), 2),
            "recall_pct": round(float(rec_c[i] * 100.0), 2),
            "f1_pct": round(float(f1_c[i] * 100.0), 2),
        }

    model.save(OUT_MODEL_PATH)
    os.makedirs(os.path.dirname(OUT_REPORT_PATH), exist_ok=True)
    report = {
        "model_file": "disaster_detection_v2.h5",
        "backbone": "MobileNetV2",
        "img_size": list(IMG_SIZE),
        "val_accuracy_pct": round(float(val_acc * 100.0), 2),
        "val_macro_f1_pct": round(float(val_macro_f1 * 100.0), 2),
        "test_accuracy_pct": round(float(acc * 100.0), 2),
        "test_macro_f1_pct": round(float(macro_f1 * 100.0), 2),
        "test_weighted_f1_pct": round(float(weighted_f1 * 100.0), 2),
        "latency_mean_ms": round(float(np.mean(latencies_ms)), 2),
        "latency_p95_ms": round(float(np.percentile(latencies_ms, 95)), 2),
        "per_class": per_class,
    }
    with open(OUT_REPORT_PATH, "w") as f:
        json.dump(report, f, indent=2)

    print(f"\nSaved model  -> {OUT_MODEL_PATH}")
    print(f"Saved report -> {OUT_REPORT_PATH}")


if __name__ == "__main__":
    main()
import os
import cv2
import numpy as np

# Compatibility patch for NumPy 1.24+ with TensorFlow 2.5.0
np.object = object
np.bool = bool
np.int = int
np.float = float
np.typeDict = np.sctypeDict

import tensorflow as tf
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AIDER_DIR = os.path.join(BASE_DIR, "AIDER")
MODEL_PATH = os.path.join(BASE_DIR, "model", "disaster_detection_v2.h5")

CLASSES = ["collapsed_building", "fire", "flood", "normal", "traffic_incident"]
FOLDER_NAMES = ["collapsed_building", "fire", "flooded_areas", "normal", "traffic_incident"]
DISPLAY_LABELS = ["Collapsed\nBldg", "Fire", "Flood", "Normal", "Traffic\nIncident"]

# 1. Gather file paths and labels
filepaths, labels = [], []
for idx, folder_name in enumerate(FOLDER_NAMES):
    cls_dir = os.path.join(AIDER_DIR, folder_name)
    for fname in sorted(os.listdir(cls_dir)):
        if fname.lower().endswith((".jpg", ".jpeg", ".png")):
            filepaths.append(os.path.join(cls_dir, fname))
            labels.append(idx)

filepaths = np.array(filepaths)
labels = np.array(labels)

# 2. Recreate the stratified 70 / 15 / 15 split
_, X_temp, _, y_temp = train_test_split(
    filepaths, labels, test_size=0.30, stratify=labels, random_state=42
)
_, X_test, _, y_test = train_test_split(
    X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=42
)

# 3. Load and preprocess test images (224x224 RGB normalized to [-1, 1])
X_imgs = []
for p in X_test:
    img = cv2.imread(p)
    img = cv2.cvtColor(cv2.resize(img, (224, 224)), cv2.COLOR_BGR2RGB)
    X_imgs.append((img.astype(np.float32) / 127.5) - 1.0)
X_imgs = np.array(X_imgs, dtype=np.float32)

# 4. Predict and build the 5x5 confusion matrix
model = tf.keras.models.load_model(MODEL_PATH, compile=False)
probs = model.predict(X_imgs, batch_size=32, verbose=1)
y_pred = np.argmax(probs, axis=1)

cm = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)
np.add.at(cm, (y_test, y_pred), 1)

cm_pct = cm / cm.sum(axis=1, keepdims=True) * 100.0
overall_acc = np.trace(cm) / cm.sum() * 100.0

annot = np.empty_like(cm, dtype=object)
for i in range(len(CLASSES)):
    for j in range(len(CLASSES)):
        annot[i, j] = f"{cm[i, j]}\n({cm_pct[i, j]:.1f}%)"

# 5. Plot publication-ready 5x5 heatmap
fig, ax = plt.subplots(figsize=(7.6, 6.2), dpi=300)
sns.set_theme(style="white")

sns.heatmap(
    cm_pct,
    annot=annot,
    fmt="s",
    cmap="Blues",
    vmin=0.0,
    vmax=100.0,
    linewidths=1.5,
    linecolor="white",
    cbar_kws={"label": "Row-Normalized Recall (%)"},
    annot_kws={"size": 10, "weight": "bold"},
    ax=ax,
)

ax.set_xlabel("Predicted Class", fontsize=11, fontweight="bold", labelpad=10, color="#1e293b")
ax.set_ylabel("True Class", fontsize=11, fontweight="bold", labelpad=10, color="#1e293b")
ax.set_xticklabels(DISPLAY_LABELS, fontsize=9.5, fontweight="bold", color="#1e293b")
ax.set_yticklabels(DISPLAY_LABELS, fontsize=9.5, fontweight="bold", color="#1e293b", rotation=0)
ax.set_title(
    f"5×5 Confusion Matrix — Fine-Tuned MobileNetV2 (AIDER Test Set, N = {cm.sum()}, Acc = {overall_acc:.2f}%)",
    fontsize=10.8,
    fontweight="bold",
    pad=14,
    color="#0f172a",
)

plt.tight_layout()
plt.savefig(os.path.join(BASE_DIR, "confusion_matrix_5x5.png"), dpi=300, bbox_inches="tight")
print(f"Saved confusion_matrix_5x5.png (Overall Accuracy: {overall_acc:.2f}%)")
plt.show()
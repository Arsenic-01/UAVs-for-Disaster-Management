import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import pandas as pd

classes = ["Collapsed Bldg", "Fire", "Flood", "Normal", "Traffic Incident"]
support = np.array([76, 78, 79, 658, 73])
precision = np.array([0.9296, 0.9867, 0.9268, 0.9804, 0.8919])
recall = np.array([0.8684, 0.9487, 0.9620, 0.9863, 0.9041])

tp = np.round(support * recall).astype(int)
fn = support - tp
total_n = support.sum()
fp = np.round(tp * (1.0 - precision) / precision).astype(int)
tn = total_n - (tp + fp + fn)

# One-vs-rest accuracy per class: (TP + TN) / N
class_acc_pct = (tp + tn) / total_n * 100.0

df_matrix = pd.DataFrame(
    {
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "Acc (%)": class_acc_pct,
    },
    index=classes,
)

annot_labels = np.empty_like(df_matrix.values, dtype=object)
rate_matrix = np.zeros_like(df_matrix.values, dtype=float)

for i in range(len(classes)):
    pos_total = max(tp[i] + fn[i], 1)
    neg_total = max(tn[i] + fp[i], 1)

    annot_labels[i, 0] = f"{tp[i]}\n({tp[i]/pos_total*100:.1f}%)"
    annot_labels[i, 1] = f"{fp[i]}\n({fp[i]/neg_total*100:.1f}%)"
    annot_labels[i, 2] = f"{tn[i]}\n({tn[i]/neg_total*100:.1f}%)"
    annot_labels[i, 3] = f"{fn[i]}\n({fn[i]/pos_total*100:.1f}%)"
    annot_labels[i, 4] = f"{class_acc_pct[i]:.2f}%"

    rate_matrix[i, 0] = tp[i] / pos_total
    rate_matrix[i, 1] = 1.0 - (fp[i] / neg_total)
    rate_matrix[i, 2] = tn[i] / neg_total
    rate_matrix[i, 3] = 1.0 - (fn[i] / pos_total)
    rate_matrix[i, 4] = class_acc_pct[i] / 100.0

fig, ax = plt.subplots(figsize=(9.8, 5.2), dpi=300)
sns.set_theme(style="white")
cmap = sns.light_palette("#1d6f72", as_cmap=True)

sns.heatmap(
    rate_matrix,
    annot=annot_labels,
    fmt="s",
    cmap=cmap,
    vmin=0.0,
    vmax=1.05,
    linewidths=2.0,
    linecolor="white",
    cbar_kws={"label": "Relative Rate (0.0 - 1.0)"},
    annot_kws={"size": 10.5, "weight": "bold", "color": "#0f172a"},
    ax=ax,
)

ax.set_xticklabels(
    [
        "TP\n(True Positives)",
        "FP\n(False Positives)",
        "TN\n(True Negatives)",
        "FN\n(False Negatives)",
        "Accuracy\n((TP+TN)/N)",
    ],
    fontsize=9.8,
    fontweight="bold",
    color="#1e293b",
)
ax.set_yticklabels(classes, fontsize=10, fontweight="bold", color="#1e293b", rotation=0)
ax.set_title(
    "Per-Class TP, FP, TN, FN & Accuracy - disaster_detection.h5 (Overall: 96.58%)",
    fontsize=11.5,
    fontweight="bold",
    pad=14,
    color="#0f172a",
)

plt.tight_layout()
plt.savefig("tp_fp_tn_fn_accuracy_matrix.png", dpi=300, bbox_inches="tight")
plt.show()
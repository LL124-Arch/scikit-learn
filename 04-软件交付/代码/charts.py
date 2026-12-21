import os

# 个别机器上存在失效的字体目录，matplotlib 首次建字体缓存会因此报错，这里临时容错
_listdir = os.listdir


def _safe_listdir(path):
    try:
        return _listdir(path)
    except OSError:
        return []


os.listdir = _safe_listdir
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
os.listdir = _listdir
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

BLUE = "#3465a4"
ORANGE = "#e07b39"
GREY = "#9a9a9a"


def prob_hist(fig, probs, threshold):
    fig.clear()
    ax = fig.add_subplot(111)
    ax.hist(probs, bins=np.arange(0, 1.05, 0.05), color=BLUE, edgecolor="white")
    ax.axvline(threshold, color=ORANGE, linestyle="--", linewidth=1.5,
               label=f"判定阈值 {threshold:.2f}")
    ax.set_xlabel("预测为热门的概率")
    ax.set_ylabel("仓库数量（个）")
    ax.set_title("预测概率分布")
    ax.set_xlim(0, 1)
    ax.legend()
    fig.tight_layout()


def class_pie(fig, labels):
    fig.clear()
    ax = fig.add_subplot(111)
    n_hot = int(sum(1 for x in labels if x == "热门"))
    n_cold = len(labels) - n_hot
    sizes = [n_hot, n_cold]
    names = [f"热门（{n_hot} 个）", f"非热门（{n_cold} 个）"]
    colors = [ORANGE, BLUE]
    keep = [(s, n, c) for s, n, c in zip(sizes, names, colors) if s > 0]
    ax.pie([k[0] for k in keep], colors=[k[2] for k in keep],
           autopct=lambda p: f"{p:.1f}%", startangle=90,
           textprops={"fontsize": 10})
    ax.legend([k[1] for k in keep], loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    ax.set_title("预测类别分布（热门 = 预计进入同语言星标前 25%）")
    fig.tight_layout()


def importance_bar(fig, items):
    fig.clear()
    ax = fig.add_subplot(111)
    names = [k for k, _ in items][::-1]
    vals = [v for _, v in items][::-1]
    ax.barh(names, vals, color=BLUE)
    ax.set_xlabel("重要性（不纯度下降占比）")
    ax.set_title("随机森林特征重要性（前 12 项）")
    for y, v in enumerate(vals):
        ax.text(v + 0.002, y, f"{v:.3f}", va="center", fontsize=8)
    ax.set_xlim(0, max(vals) * 1.18)
    fig.tight_layout()


def confusion(fig, y_true, y_pred):
    fig.clear()
    ax = fig.add_subplot(111)
    mat = np.zeros((2, 2), dtype=int)
    for t, p in zip(y_true, y_pred):
        mat[int(t), int(p)] += 1
    im = ax.imshow(mat, cmap="Blues")
    ax.set_xticks([0, 1], ["预测非热门", "预测热门"])
    ax.set_yticks([0, 1], ["实际非热门", "实际热门"])
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(mat[i, j]), ha="center", va="center",
                    fontsize=14, color="white" if mat[i, j] > mat.max() / 2 else "black")
    ax.set_title("实际标签与预测结果对比（混淆矩阵）")
    cb = fig.colorbar(im, ax=ax, shrink=0.8)
    cb.set_label("仓库数量（个）")
    fig.tight_layout()

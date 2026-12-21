import json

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
matplotlib.use("Agg")
import matplotlib.pyplot as plt
os.listdir = _listdir
import numpy as np
import pandas as pd

from common import FIG, REPORTS, ROOT

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 300
plt.rcParams["savefig.bbox"] = "tight"

GREY = "#7f8c8d"
BLUE = "#3b6ea5"
LIGHT = "#a8c0d8"


def fig1():
    df = pd.read_csv(REPORTS / "model_comparison.csv")
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    y = np.arange(len(df))
    ax.barh(y - 0.2, df["F1"], height=0.38, color=BLUE, label="F1")
    ax.barh(y + 0.2, df["PR_AUC"], height=0.38, color=LIGHT, label="PR-AUC")
    ax.set_yticks(y)
    ax.set_yticklabels(df["模型"])
    ax.invert_yaxis()
    ax.set_xlabel("验证集得分")
    ax.set_xlim(0, 0.8)
    for i, (f1, pr) in enumerate(zip(df["F1"], df["PR_AUC"])):
        ax.text(f1 + 0.01, i - 0.2, f"{f1:.3f}", va="center", fontsize=7)
        ax.text(pr + 0.01, i + 0.2, f"{pr:.3f}", va="center", fontsize=7)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(FIG / "fig1_model_comparison.png")
    plt.close(fig)


def fig2():
    df = pd.read_csv(REPORTS / "tuning_results.csv")
    rf = df[df["模型"] == "随机森林"].reset_index(drop=True)
    gb = df[df["模型"] == "梯度提升树"].reset_index(drop=True)
    lr = df[df["模型"] == "逻辑回归"].reset_index(drop=True)
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 3.0))
    for ax, sub, title in zip(axes, [rf, gb, lr], ["随机森林 19 组", "梯度提升树 17 组", "逻辑回归 5 组"]):
        idx = np.arange(len(sub))
        ax.plot(idx, sub["F1"], marker="o", ms=3, color=BLUE, label="F1")
        ax.plot(idx, sub["PR_AUC"], marker="s", ms=3, color=GREY, label="PR-AUC")
        best = int(sub["F1"].idxmax())
        ax.axvline(best, ls="--", lw=0.8, color="#c0392b")
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("参数组序号（0 为初始参数）", fontsize=8)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.tick_params(labelsize=7)
        ax.set_ylim(0.4, 0.78)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("验证集得分", fontsize=8)
    axes[0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / "fig2_param_tuning.png")
    plt.close(fig)


def fig3():
    df = pd.read_csv(REPORTS / "data_scheme_comparison.csv")
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    x = np.arange(len(df))
    colors = [BLUE] + [GREY] * (len(df) - 1)
    ax.bar(x, df["F1"], color=colors, width=0.55)
    for i, v in enumerate(df["F1"]):
        ax.text(i, v + 0.01, f"{v:.3f}", ha="center", fontsize=8)
    ax.axhline(df["F1"].iloc[0], ls="--", lw=0.8, color="#c0392b", label="初始方案 F1")
    ax.set_xticks(x)
    ax.set_xticklabels(df["方案"], fontsize=8)
    ax.set_ylim(0.4, 0.72)
    ax.set_ylabel("验证集 F1")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(FIG / "fig3_data_schemes.png")
    plt.close(fig)


def fig4():
    cases = pd.read_csv(REPORTS / "valid_cases.csv")
    groups = pd.read_csv(REPORTS / "case_group_performance.csv")
    lang = groups[groups["分组"].str.startswith("语言=")].copy()
    lang["语言"] = lang["分组"].str.replace("语言=", "", regex=False)
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.2), gridspec_kw={"width_ratios": [1, 1.5]})
    ax = axes[0]
    cm = pd.crosstab(cases["真实标签"], cases["预测标签"])
    mat = np.array([[cm.loc[0, 0], cm.loc[0, 1]], [cm.loc[1, 0], cm.loc[1, 1]]])
    ax.imshow(mat, cmap="Blues", vmin=0, vmax=mat.max() * 1.2)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(mat[i, j]), ha="center", va="center", fontsize=10,
                    color="white" if mat[i, j] > mat.max() * 0.6 else "black")
    ax.set_xticks([0, 1], ["判非热门", "判热门"])
    ax.set_yticks([0, 1], ["实际非热门", "实际热门"])
    ax.set_title("验证集混淆矩阵", fontsize=9)
    ax.tick_params(labelsize=8)

    ax = axes[1]
    order = lang.sort_values("F1")
    ax.barh(order["语言"], order["F1"], color=BLUE, height=0.55)
    for i, v in enumerate(order["F1"]):
        ax.text(v + 0.01, i, f"{v:.2f}", va="center", fontsize=8)
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("验证集 F1")
    ax.set_title("分语言表现", fontsize=9)
    ax.tick_params(labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "fig4_case_analysis.png")
    plt.close(fig)


def fig5():
    df = pd.read_csv(REPORTS / "stability_rounds.csv")
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    for name, color, marker in (("A 调参后随机森林", BLUE, "o"), ("B 精简字段+类别权重", GREY, "s")):
        sub = df[df["方案"] == name]
        ax.plot(sub["轮次"], sub["F1"], marker=marker, ms=4, color=color, label=name)
        ax.axhline(sub["F1"].mean(), ls=":", lw=0.9, color=color)
    ax.set_xlabel("重新抽样的轮次")
    ax.set_ylabel("验证集 F1")
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_ylim(0.42, 0.66)
    ax.legend(frameon=False, fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(FIG / "fig5_stability.png")
    plt.close(fig)


def fig6():
    pr = pd.read_csv(REPORTS / "test_pr_curve.csv")
    metrics = json.loads((REPORTS / "final_test_metrics.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.1))
    ax = axes[0]
    ax.plot(pr["召回率"], pr["精确率"], color=BLUE, lw=1.4)
    ax.fill_between(pr["召回率"], pr["精确率"], color=LIGHT, alpha=0.35)
    ax.set_xlabel("召回率")
    ax.set_ylabel("精确率")
    ax.set_title(f"测试集 PR 曲线（PR-AUC={metrics['PR_AUC']:.3f}）", fontsize=9)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.spines[["top", "right"]].set_visible(False)
    ax = axes[1]
    mat = np.array([[metrics["TN"], metrics["FP"]], [metrics["FN"], metrics["TP"]]])
    ax.imshow(mat, cmap="Blues", vmin=0, vmax=mat.max() * 1.2)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(mat[i, j]), ha="center", va="center", fontsize=10,
                    color="white" if mat[i, j] > mat.max() * 0.6 else "black")
    ax.set_xticks([0, 1], ["判非热门", "判热门"])
    ax.set_yticks([0, 1], ["实际非热门", "实际热门"])
    ax.set_title(f"测试集混淆矩阵（F1={metrics['F1']:.3f}）", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "fig6_final_test.png")
    plt.close(fig)


if __name__ == "__main__":
    for fn in (fig1, fig2, fig3, fig4, fig5, fig6):
        fn()
        print("ok", fn.__name__)

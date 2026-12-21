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
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
os.listdir = _listdir

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 300
plt.rcParams["font.size"] = 9
plt.rcParams["axes.titlesize"] = 9.5
plt.rcParams["axes.labelsize"] = 9
plt.rcParams["xtick.labelsize"] = 8.5
plt.rcParams["ytick.labelsize"] = 8.5
plt.rcParams["legend.fontsize"] = 8.5
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.25
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

C_MAIN = "#3a6ea5"
C_ALT = "#c05a3e"


def log10(s):
    return np.log10(s.clip(lower=1))


def fig_star_dist(df):
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.5))
    ax = axes[0]
    x = log10(df["stargazers_count"])
    ax.hist(x, bins=40, color=C_MAIN, alpha=0.85)
    q50 = df["stargazers_count"].median()
    q75 = df["stargazers_count"].quantile(0.75)
    for v, c in [(q50, "#444444"), (q75, C_ALT)]:
        ax.axvline(np.log10(v), color=c, ls="--", lw=1.2)
    ax.text(0.97, 0.96, f"中位数 {q50:.0f}\n75 分位 {q75:.0f}", transform=ax.transAxes,
            ha="right", va="top", fontsize=8,
            bbox=dict(facecolor="white", edgecolor="#cccccc", lw=0.6, alpha=0.9, pad=3))
    ax.set_xlabel("星标数（log10）")
    ax.set_ylabel("仓库数")
    ax.set_title("(a) 星标数分布")

    ax = axes[1]
    q = df.groupby("language")["stargazers_count"].quantile(0.75).sort_values()
    ax.barh(q.index, q.values, color=C_MAIN, alpha=0.85)
    for i, v in enumerate(q.values):
        ax.text(v * 1.05, i, f"{v:.0f}", va="center", fontsize=8.5)
    ax.set_xscale("log")
    ax.set_xlabel("同语言 75 分位阈值（log 轴）")
    ax.set_title("(b) 各语言的高热度阈值")
    fig.tight_layout()
    fig.savefig("figures/fig1_star_distribution.png", bbox_inches="tight")
    plt.close(fig)
    return q


def fig_language(df):
    g = df.groupby("language").agg(n=("full_name", "size"),
                                   med=("stargazers_count", "median"),
                                   age=("age_days", "median"))
    g = g.sort_values("n")
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.6))
    ax = axes[0]
    ax.barh(g.index, g["n"], color=C_MAIN, alpha=0.85)
    for i, v in enumerate(g["n"]):
        ax.text(v + 2, i, str(int(v)), va="center", fontsize=8.5)
    ax.set_xlabel("样本数")
    ax.set_title("(a) 各语言样本量")

    ax = axes[1]
    data = [log10(df.loc[df["language"] == k, "stargazers_count"]).values for k in g.index]
    bp = ax.boxplot(data, vert=False, tick_labels=g.index, patch_artist=True, widths=0.6)
    for patch in bp["boxes"]:
        patch.set_facecolor("#b9cde5")
        patch.set_edgecolor("#4a4a4a")
    ax.set_xlabel("星标数（log10）")
    ax.set_title("(b) 各语言星标分布")
    fig.tight_layout()
    fig.savefig("figures/fig2_language_profile.png", bbox_inches="tight")
    plt.close(fig)
    return g


def fig_age(df):
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.6))
    ax = axes[0]
    x = df["age_days"] / 365.0
    y = log10(df["stargazers_count"])
    ax.scatter(x, y, s=9, alpha=0.35, color=C_MAIN, edgecolors="none", label="仓库")
    bins = np.arange(0, x.max() + 2, 2.0)
    idx = np.digitize(x, bins)
    mid, med = [], []
    for i in range(1, len(bins)):
        m = idx == i
        if m.sum() >= 30:
            mid.append((bins[i - 1] + bins[i - 1] + 2) / 2)
            med.append(y[m].median())
    ax.plot(mid, med, color=C_ALT, lw=2, marker="o", ms=4, label="分箱中位数")
    r = np.corrcoef(df["age_days"], log10(df["stargazers_count"]))[0, 1]
    ax.set_xlabel("仓库年龄（年）")
    ax.set_ylabel("星标数（log10）")
    ax.set_title(f"(a) 年龄与星标数（r = {r:.2f}）")
    ax.legend(frameon=False, fontsize=9, loc="lower right")

    ax = axes[1]
    edges = [0, 365, 730, 1095, 1825, 1e9]
    labels = ["<1 年", "1~2 年", "2~3 年", "3~5 年", ">5 年"]
    grp = pd.cut(df["age_days"], bins=edges, labels=labels, right=False)
    p = df.groupby(grp, observed=False)["label_hot"].agg(["mean", "size"])
    ax.bar(p.index.astype(str), p["mean"] * 100, color=C_MAIN, alpha=0.85)
    for i, (m, s) in enumerate(zip(p["mean"], p["size"])):
        ax.text(i, m * 100 + 1.5, f"{m:.1%}\n(n={s})", ha="center", fontsize=8.5)
    ax.set_ylim(0, 100)
    ax.set_ylabel("高热度比例（%）")
    ax.set_xlabel("仓库年龄分组")
    ax.set_title("(b) 各年龄组的高热度比例")
    fig.tight_layout()
    fig.savefig("figures/fig3_age_vs_star.png", bbox_inches="tight")
    plt.close(fig)
    return r, p


def fig_year(df):
    y = pd.to_datetime(df["created_at"], utc=True).dt.year
    g = df.assign(year=y).groupby("year").agg(n=("label_hot", "size"), pos=("label_hot", "mean"))
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    ax.bar(g.index, g["n"], color=C_MAIN, alpha=0.8, label="样本数")
    ax.set_xlabel("创建年份")
    ax.set_ylabel("样本数")
    ax.set_xticks(list(g.index))
    ax.set_xticklabels([str(int(v)) for v in g.index], rotation=45)
    ax.set_ylim(0, g["n"].max() * 1.3)
    ax2 = ax.twinx()
    ax2.plot(g.index, g["pos"] * 100, color=C_ALT, marker="o", lw=2, label="高热度比例")
    ax2.set_ylabel("高热度比例（%）")
    ax2.set_ylim(0, 100)
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=9, loc="upper left", ncol=2)
    ax.set_title("按创建年份的样本量与高热度比例", pad=12)
    fig.tight_layout()
    fig.savefig("figures/fig4_year_trend.png", bbox_inches="tight")
    plt.close(fig)
    return g


def fig_coverage(df):
    cov = {
        "仓库元数据": 1.0,
        "README 文本": (df["readme_missing"] == 0).mean(),
        "许可证": df["has_license"].mean(),
        "简介": (df["description_missing"] == 0).mean(),
        "话题标签": (df["topics_count"] > 0).mean(),
        "npm 包": (df.loc[df["language"].isin(["JavaScript", "TypeScript"]), "has_npm"]).mean(),
        "PyPI 包": (df.loc[df["language"].isin(["Python", "Jupyter Notebook"]), "has_pypi"]).mean(),
    }
    s = pd.Series(cov).sort_values()
    fig, ax = plt.subplots(figsize=(6.2, 3.3))
    colors = [C_ALT if v < 0.9 else C_MAIN for v in s.values]
    ax.barh(s.index, s.values * 100, color=colors, alpha=0.85)
    for i, v in enumerate(s.values):
        ax.text(v * 100 + 1, i, f"{v:.1%}", va="center", fontsize=9)
    ax.set_xlim(0, 108)
    ax.set_xlabel("有效覆盖率（%）")
    ax.set_title("各字段在样本中的覆盖率")
    fig.tight_layout()
    fig.savefig("figures/fig5_coverage.png", bbox_inches="tight")
    plt.close(fig)
    return s


def fig_signal(df):
    d = df.copy()
    d["log_size"] = np.log10(d["size_kb"].clip(lower=1))
    d["log_forks"] = np.log10(d["forks_count"].clip(lower=1))
    d["log_issues"] = np.log10(d["open_issues_count"].clip(lower=1))
    cols = [
        ("has_license", "是否有许可证", "立项型"),
        ("topics_count", "话题标签数", "立项型"),
        ("desc_len", "简介长度", "立项型"),
        ("readme_words", "README 词数", "立项型"),
        ("readme_has_install", "README 有安装说明", "立项型"),
        ("readme_truncated", "README 达截断上限", "立项型"),
        ("age_days", "仓库年龄", "结果型"),
        ("idle_days", "距上次推送天数", "结果型"),
        ("log_size", "仓库体积（log）", "结果型"),
        ("log_forks", "fork 数（log）", "结果型"),
        ("log_issues", "未关闭 issue 数（log）", "结果型"),
        ("fork_star_ratio", "fork 与星标之比", "结果型"),
        ("issues_per_kstar", "每千星 issue 数", "结果型"),
    ]
    rows = []
    for c, label, kind in cols:
        s = pd.to_numeric(d[c], errors="coerce")
        m = s.notna()
        r = np.corrcoef(s[m], d.loc[m, "label_hot"])[0, 1]
        rows.append({"变量": label, "kind": kind, "r": r})
    s = pd.DataFrame(rows).assign(absr=lambda x: x["r"].abs()).sort_values("absr")
    fig, ax = plt.subplots(figsize=(6.6, 4.2))
    colors = [C_MAIN if k == "立项型" else C_ALT for k in s["kind"]]
    ax.barh(s["变量"], s["r"], color=colors, alpha=0.85)
    ax.axvline(0, color="#333333", lw=0.8)
    ax.set_xlabel("与标签的点二列相关系数")
    ax.set_title("各变量与高热度标签的关联强度")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=C_MAIN, alpha=0.85, label="立项时刻可得"),
                       Patch(color=C_ALT, alpha=0.85, label="随时间累积")],
              frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    fig.savefig("figures/fig6_feature_signal.png", bbox_inches="tight")
    plt.close(fig)
    return s


def main():
    df = pd.read_csv("data/processed/repo_clean.csv")
    q = fig_star_dist(df)
    g = fig_language(df)
    r_age, age_grp = fig_age(df)
    y = fig_year(df)
    cov = fig_coverage(df)
    sig = fig_signal(df)

    findings = [
        {"问题": "星标数的分布形态如何，同语言 75 分位阈值是否可比",
         "结果": f"中位数 {df['stargazers_count'].median():.0f}，75 分位 {df['stargazers_count'].quantile(0.75):.0f}，最大值 {df['stargazers_count'].max()};各语言阈值 {q.min():.0f}~{q.max():.0f}",
         "图": "fig1_star_distribution.png"},
        {"问题": "各语言的样本量与星标水平是否均衡",
         "结果": f"样本量 {g['n'].min()}~{g['n'].max()}；星标中位数 {g['med'].min():.0f}~{g['med'].max():.0f}",
         "图": "fig2_language_profile.png"},
        {"问题": "仓库年龄与星标数的关系", "结果": f"皮尔逊相关 r={r_age:.2f}",
         "图": "fig3_age_vs_star.png"},
        {"问题": "不同创建年份的样本量与高热度比例",
         "结果": f"2026 年 {int(y.loc[2026, 'n'])} 条占 {y.loc[2026, 'n'] / len(df):.1%}，正类比例仅 {y.loc[2026, 'pos']:.1%}",
         "图": "fig4_year_trend.png"},
        {"问题": "各字段覆盖率差异及其对建模的影响", "结果": "；".join(f"{k} {v:.1%}" for k, v in cov.items()),
         "图": "fig5_coverage.png"},
        {"问题": "哪些变量与标签关联最强，是否存在结果变量泄漏",
         "结果": "；".join(f"{r['变量']} {r['r']:+.2f}" for _, r in sig.tail(5).iterrows()),
         "图": "fig6_feature_signal.png"},
    ]
    pd.DataFrame(findings).to_csv("reports/eda_findings.csv", index=False, encoding="utf-8-sig")

    with open("reports/eda_stats.json", "w", encoding="utf-8") as f:
        json.dump({
            "q75": {k: float(v) for k, v in q.items()},
            "lang": {k: {"n": int(v["n"]), "med": float(v["med"]), "age": float(v["age"])} for k, v in g.iterrows()},
            "corr_age": float(r_age),
            "year": {int(k): {"n": int(v["n"]), "pos": float(v["pos"])} for k, v in y.iterrows()},
            "coverage": {k: float(v) for k, v in cov.items()},
            "signal": {r["变量"]: float(r["r"]) for _, r in sig.iterrows()},
        }, f, ensure_ascii=False, indent=2)

    print(pd.DataFrame(findings)[["问题", "结果"]].to_string(index=False))


if __name__ == "__main__":
    main()
import json

import pandas as pd
from sklearn.model_selection import train_test_split

from build_candidates import EARLY_COLS, apply_label, thresholds

AUDIT_COLS = ["full_name", "created_at", "stargazers_count", "star_q75_by_lang"]
FEATURES = [c for c in EARLY_COLS if c != "full_name"]
SEED = 42

FIELD_DOC = {
    "full_name": ("文本", "仓库全名 owner/repo，主键与跨源连接字段", "S1", "否"),
    "created_at": ("时间", "仓库创建时间（UTC）", "S1", "否"),
    "language": ("类别", "主语言，8 个目标语言之一", "S1", "是"),
    "owner_type": ("类别", "账号类型：Organization 或 User", "S1", "是"),
    "age_days": ("数值", "创建至快照日的天数", "S1 派生", "是"),
    "size_kb": ("数值", "仓库体积（KB），建模取 log", "S1", "是"),
    "has_license": ("0/1", "是否声明可识别许可证", "S1 派生", "是"),
    "topics_count": ("数值", "话题标签数量", "S1 派生", "是"),
    "desc_len": ("数值", "仓库简述字符数", "S1 派生", "是"),
    "has_wiki": ("0/1", "是否开启 Wiki", "S1", "是"),
    "has_pages": ("0/1", "是否部署 Pages", "S1", "是"),
    "has_discussions": ("0/1", "是否开启 Discussions", "S1", "是"),
    "readme_words": ("数值", "README 词数，达 4000 字符上限时不再增长", "S2 派生", "是"),
    "readme_has_install": ("0/1", "README 是否给出安装命令", "S2 派生", "是"),
    "readme_has_badge": ("数值", "README 中徽章标记数量", "S2 派生", "是"),
    "readme_truncated": ("0/1", "README 是否达到采集截断上限", "S2 派生", "是"),
    "readme_missing": ("0/1", "README 是否抓取失败", "S2 派生", "是"),
    "description_missing": ("0/1", "是否缺少仓库简介", "S1 派生", "是"),
    "has_npm": ("0/1", "是否在 npm 命中同名包", "S3", "是"),
    "has_pypi": ("0/1", "是否在 PyPI 命中同名包", "S4", "是"),
    "stargazers_count": ("数值", "快照时刻星标数，仅用于生成标签", "S1", "否"),
    "star_q75_by_lang": ("数值", "该仓库所属语言的 75 分位阈值", "S1 派生", "否"),
    "label_hot": ("0/1", "标签：星标数是否不低于同语言 75 分位", "S1 派生", "标签"),
    "split": ("类别", "划分标记：train / valid / test", "脚本生成", "否"),
}


def main():
    full = pd.read_csv("data/processed/repo_clean.csv")
    thr = thresholds(full)
    full["label_hot"] = apply_label(full, thr)
    full["star_q75_by_lang"] = full["language"].map(thr)

    df = full[full["age_days"] >= 365].sort_values("full_name").reset_index(drop=True)

    strat = df["language"].astype(str) + "_" + df["label_hot"].astype(str)
    train_idx, rest_idx = train_test_split(df.index, test_size=0.3, random_state=SEED, stratify=strat)
    valid_idx, test_idx = train_test_split(rest_idx, test_size=0.5, random_state=SEED,
                                           stratify=strat.loc[rest_idx])
    df["split"] = "train"
    df.loc[valid_idx, "split"] = "valid"
    df.loc[test_idx, "split"] = "test"

    cols = ["full_name", "created_at", "language", "owner_type", "age_days", "size_kb", "has_license",
            "topics_count", "desc_len", "has_wiki", "has_pages", "has_discussions", "readme_words",
            "readme_has_install", "readme_has_badge", "readme_truncated", "readme_missing",
            "description_missing", "has_npm", "has_pypi", "stargazers_count", "star_q75_by_lang",
            "label_hot", "split"]
    out = df[cols].copy()
    out.to_csv("data/final/dataset.csv", index=False, encoding="utf-8")

    fields = pd.DataFrame([{"字段": k, "类型": v[0], "含义": v[1], "来源": v[2], "是否入模": v[3]}
                           for k, v in FIELD_DOC.items()])
    fields.to_csv("data/final/fields.csv", index=False, encoding="utf-8-sig")

    splits = df[["full_name", "language", "label_hot", "split"]].copy()
    splits.to_csv("data/final/splits.csv", index=False, encoding="utf-8")

    g = df.groupby("split").agg(样本量=("full_name", "size"), 正类=("label_hot", "sum"))
    g["正类比例"] = (g["正类"] / g["样本量"]).round(3)
    lang = df.groupby("language").agg(样本量=("full_name", "size"), 正类=("label_hot", "sum"),
                                      阈值=("star_q75_by_lang", "first"))
    lang["正类比例"] = (lang["正类"] / lang["样本量"]).round(3)

    lines = ["# 最终数据集说明\n",
             f"样本量 {len(df)} 条，从清洗后的 1092 条中筛出创建满 365 天的样本，",
             f"正类 {int(df['label_hot'].sum())} 条（{df['label_hot'].mean():.1%}）。\n",
             "## 划分方式\n",
             "按（语言 × 标签）分层随机划分，比例 7:1.5:1.5，随机种子 42。\n",
             "| 划分 | 样本量 | 正类 | 正类比例 |", "| --- | --- | --- | --- |"]
    for k, r in g.iterrows():
        lines.append(f"| {k} | {int(r['样本量'])} | {int(r['正类'])} | {r['正类比例']:.1%} |")
    lines += ["", "## 各语言样本量\n", "| 语言 | 样本量 | 正类 | 75 分位阈值 |", "| --- | --- | --- | --- |"]
    for k, r in lang.iterrows():
        lines.append(f"| {k} | {int(r['样本量'])} | {int(r['正类'])} | {r['阈值']:.0f} |")
    lines.append("")

    with open("reports/final_summary.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    with open("data/final/dataset_info.json", "w", encoding="utf-8") as f:
        json.dump({
            "n": len(df),
            "features": FEATURES,
            "label": "label_hot",
            "label_rule": "stargazers_count >= 同语言 75 分位（阈值在本数据集上估计）",
            "threshold": {k: float(v) for k, v in thr.items()},
            "split": {k: int(v) for k, v in g["样本量"].items()},
            "seed": SEED,
        }, f, ensure_ascii=False, indent=2)

    print(g.to_string())
    print(lang.to_string())
    print(f"最终数据集 {len(df)} 条，{len(FEATURES)} 个入模特征")


if __name__ == "__main__":
    main()
import json

import pandas as pd

RESULT_COLS = ["forks_count", "open_issues_count", "fork_star_ratio", "issues_per_kstar", "idle_days"]
ECO_COLS = ["npm_package", "npm_downloads_last_month", "npm_versions",
            "pypi_package", "pypi_downloads_last_month", "pypi_releases", "ecosystem_downloads"]

EARLY_COLS = ["full_name", "language", "owner_type", "age_days", "size_kb", "has_license",
              "topics_count", "desc_len", "has_wiki", "has_pages", "has_discussions",
              "readme_words", "readme_has_install", "readme_has_badge",
              "readme_truncated", "readme_missing", "description_missing", "has_npm", "has_pypi"]

AUDIT_COLS = ["stargazers_count", "forks_count", "open_issues_count", "fork_star_ratio",
              "issues_per_kstar", "idle_days", "star_q75_by_lang"]


def thresholds(df, q=0.75):
    return df.groupby("language")["stargazers_count"].quantile(q)


def apply_label(df, thr):
    return (df["stargazers_count"] >= df["language"].map(thr)).astype(int)


def summarize(df, name, notes, basis, cols, label):
    year = pd.to_datetime(df["created_at"], utc=True).dt.year
    return {
        "编号": name,
        "调整内容": notes,
        "设计依据": basis,
        "样本量": len(df),
        "字段数": len(cols) + 1,
        "语言数": df["language"].nunique(),
        "创建年份中位数": int(year.median()),
        "2025 年后占比": round(float((year >= 2025).mean()), 3),
        "生态覆盖": round(float(((df["has_npm"] + df["has_pypi"]) > 0).mean()), 3),
        "正类比例": round(float(label.mean()), 3),
    }


def save(df, name, cols, label):
    out = df[cols].copy()
    out["label_hot"] = label.values
    out.to_csv(f"data/candidates/{name.replace(' ', '_')}.csv", index=False, encoding="utf-8")


def main():
    df = pd.read_csv("data/processed/repo_clean.csv")
    thr = thresholds(df)
    label = apply_label(df, thr)
    thr_med = thresholds(df, q=0.5)
    label_med = apply_label(df, thr_med)

    d2 = df[df["age_days"] >= 365].reset_index(drop=True)
    d3 = pd.concat([g.sample(n=min(len(g), 120), random_state=42)
                    for _, g in df.groupby("language")]).reset_index(drop=True)
    d5 = df[(df["has_npm"] + df["has_pypi"]) > 0].reset_index(drop=True)

    jobs = [
        ("D1 全量基线", df, "不做额外筛选，保留 26 个输入字段（含 fork、issue 等结果型字段）",
         "作为对照，衡量其他方案改动带来的差异", AUDIT_COLS + EARLY_COLS, label),
        ("D2 观察期满一年", d2, "只保留创建满 365 天的仓库",
         "创建不足一年的仓库高热度比例只有 7.9%，热度尚未形成", AUDIT_COLS + EARLY_COLS,
         label.loc[d2.index]),
        ("D3 语言平衡", d3, "每个语言最多保留 120 条，按随机种子 42 下采样",
         "Python 165 条、Jupyter Notebook 44 条，样本量相差近 4 倍", AUDIT_COLS + EARLY_COLS,
         label.loc[d3.index]),
        ("D4 立项特征", df, "样本不变，删去 fork、issue、闲置天数等随时间累积的字段，只留 18 个立项时刻可得的输入",
         "fork 数与标签相关 0.71，训练时可得而预测时不可得", EARLY_COLS, label),
        ("D5 生态子集", d5, "只保留在 npm 或 PyPI 命中的仓库，并加入下载量、版本数字段",
         "生态下载量是最直接的使用强度信号，但全样本覆盖率只有 10.1%", AUDIT_COLS + EARLY_COLS + ECO_COLS,
         label.loc[d5.index]),
        ("D6 中位数标签", df, "样本不变，标签阈值从同语言 75 分位改为 50 分位",
         "正类从 25% 提到 50%，缓解类别不平衡，代价是「高热度」标准变松", AUDIT_COLS + EARLY_COLS,
         label_med),
    ]

    rows = []
    for name, sub, notes, basis, cols, lab in jobs:
        save(sub, name, cols, lab)
        rows.append(summarize(sub, name, notes, basis, cols, lab))

    table = pd.DataFrame(rows)
    table.to_csv("reports/candidates.csv", index=False, encoding="utf-8-sig")
    print(table[["编号", "样本量", "字段数", "语言数", "2025 年后占比", "生态覆盖", "正类比例"]].to_string(index=False))

    with open("reports/candidates_meta.json", "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "threshold": {k: float(v) for k, v in thr.items()},
                   "threshold_median": {k: float(v) for k, v in thr_med.items()}},
                  f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
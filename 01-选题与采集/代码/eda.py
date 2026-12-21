import json

import pandas as pd


def main():
    df = pd.read_csv("data/processed/repo_dataset.csv")
    lines = []

    def add(s=""):
        lines.append(s)
        print(s)

    add("## 基本信息")
    add(f"- 样本量：{len(df)} 个仓库")
    add(f"- 语言数：{df['language'].nunique()}，涉及 {df['language'].nunique()} 个主流语言类目")
    add(f"- 创建时间范围：{df['created_at'].min()[:10]} ~ {df['created_at'].max()[:10]}")
    add(f"- 正类（高热度）比例：{df['label_hot'].mean():.1%}")
    add()
    add("## 各语言样本量与正类比例")
    g = df.groupby("language").agg(样本量=("full_name", "size"),
                                   星标中位数=("stargazers_count", "median"),
                                   正类比例=("label_hot", "mean"))
    add(g.to_string())
    add()
    add("## 缺失与覆盖率")
    for col in ["readme_len", "npm_package", "pypi_package", "license"]:
        miss = df[col].isna().mean() if df[col].dtype != "int64" else (df[col] == "").mean()
        add(f"- {col} 缺失率：{miss:.1%}")
    add(f"- README 覆盖：{(df['readme_len'] > 0).sum()} 条")
    add(f"- npm 匹配：{df['has_npm'].sum()} 条；PyPI 匹配：{df['has_pypi'].sum()} 条")
    add()
    add("## 星标分布（长尾检查）")
    q = df["stargazers_count"].describe(percentiles=[.25, .5, .75, .9, .99])
    add(q.to_string())
    add()
    add("## 生态下载量分布（已匹配样本）")
    eco = df[df["ecosystem_downloads"] > 0]["ecosystem_downloads"]
    if len(eco):
        add(eco.describe(percentiles=[.25, .5, .75, .9]).to_string())

    # 找一条三源都命中的样本，供报告第三部分使用
    # 报告第三部分固定使用这条三源都命中的样本，便于复现
    pick = "D4Vinci/Scrapling"
    full = df[df["full_name"] == pick]
    if not len(full):
        full = df[(df["has_pypi"] == 1) & (df["readme_len"] > 500)]
    if len(full):
        row = full.iloc[0]
        sample = {k: (None if pd.isna(row[k]) else
                      (row[k].item() if hasattr(row[k], "item") else row[k]))
                  for k in ["full_name", "language", "stargazers_count", "forks_count",
                            "created_at", "topics", "size_kb", "readme_len",
                            "pypi_package", "pypi_releases", "pypi_downloads_last_month",
                            "label_hot", "html_url", "description"]}
        add()
        add("## 三源同时命中的样本")
        add(json.dumps(sample, ensure_ascii=False, indent=2))
        with open("data/processed/sample_record.json", "w", encoding="utf-8") as f:
            json.dump(sample, f, ensure_ascii=False, indent=2)

    with open("data/processed/eda_summary.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()

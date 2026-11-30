import csv
import json
import os
from datetime import datetime, timezone

import pandas as pd

SNAPSHOT = datetime(2026, 11, 30, tzinfo=timezone.utc)


def load_readme(path):
    readme = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                obj = json.loads(line)
                readme[obj["full_name"]] = obj["readme"]
    return readme


def main():
    gh = pd.read_csv("data/raw/github_repos.csv")
    target_langs = ["Python", "JavaScript", "TypeScript", "Java",
                    "Go", "Rust", "C++", "Jupyter Notebook"]
    dropped = gh[~gh["language"].isin(target_langs)]
    gh = gh[gh["language"].isin(target_langs)].copy()
    readme = load_readme("data/raw/github_readme.jsonl")

    npm_path = "data/raw/npm_packages.csv"
    pypi_path = "data/raw/pypi_packages.csv"
    npm = pd.read_csv(npm_path) if os.path.exists(npm_path) else pd.DataFrame()
    pypi = pd.read_csv(pypi_path) if os.path.exists(pypi_path) else pd.DataFrame()

    gh["created_at"] = pd.to_datetime(gh["created_at"], utc=True)
    gh["pushed_at"] = pd.to_datetime(gh["pushed_at"], utc=True)
    gh["age_days"] = (SNAPSHOT - gh["created_at"]).dt.days
    gh["idle_days"] = (SNAPSHOT - gh["pushed_at"]).dt.days
    gh["issues_per_kstar"] = gh["open_issues_count"] / (gh["stargazers_count"] + 1)
    gh["fork_star_ratio"] = gh["forks_count"] / (gh["stargazers_count"] + 1)
    gh["topics_count"] = gh["topics"].fillna("").apply(
        lambda s: 0 if not s else len(s.split("|")))
    gh["desc_len"] = gh["description"].fillna("").str.len()
    gh["has_license"] = (gh["license"].fillna("NOASSERTION") != "NOASSERTION").astype(int)
    gh["readme"] = gh["full_name"].map(readme).fillna("")
    gh["readme_len"] = gh["readme"].str.len()
    gh["readme_words"] = gh["readme"].str.split().apply(len)
    gh["readme_has_install"] = gh["readme"].str.lower().str.contains(
        "install|pip install|npm install", regex=True).astype(int)
    gh["readme_has_badge"] = gh["readme"].str.count("!\\[")  # 徽章数量近似

    if not npm.empty:
        gh = gh.merge(npm[["full_name", "npm_package", "npm_downloads_last_month",
                           "npm_versions"]], on="full_name", how="left")
    else:
        gh["npm_package"] = None
        gh["npm_downloads_last_month"] = None
        gh["npm_versions"] = None

    if not pypi.empty:
        gh = gh.merge(pypi[["full_name", "pypi_package", "pypi_downloads_last_month",
                           "pypi_releases"]], on="full_name", how="left")
    else:
        gh["pypi_package"] = None
        gh["pypi_downloads_last_month"] = None
        gh["pypi_releases"] = None

    gh["has_npm"] = gh["npm_package"].notna().astype(int)
    gh["has_pypi"] = gh["pypi_package"].notna().astype(int)
    gh["ecosystem_downloads"] = gh["npm_downloads_last_month"].fillna(0) + \
        gh["pypi_downloads_last_month"].fillna(0)

    # 标签：是否进入同语言 75 分位以上的“高热度”梯队
    gh["star_q75_by_lang"] = gh.groupby("language")["stargazers_count"].transform(
        lambda s: s.quantile(0.75))
    gh["label_hot"] = (gh["stargazers_count"] >= gh["star_q75_by_lang"]).astype(int)

    os.makedirs("data/processed", exist_ok=True)
    out = "data/processed/repo_dataset.csv"
    gh.drop(columns=["readme"]).to_csv(out, index=False, encoding="utf-8")
    gh[["full_name", "language", "stargazers_count", "label_hot"]].to_csv(
        "data/processed/label_index.csv", index=False, encoding="utf-8")

    print(f"清洗：剔除主语言与检索条件不一致的 {len(dropped)} 条")
    print(f"合并完成：{len(gh)} 行，写入 {out}")
    print("各语言样本量：\n", gh["language"].value_counts().to_string())
    print(f"正类比例：{gh['label_hot'].mean():.1%}")
    print(f"README 覆盖率：{(gh['readme_len'] > 0).mean():.1%}")
    print(f"npm 匹配：{gh['has_npm'].sum()} 条，PyPI 匹配：{gh['has_pypi'].sum()} 条")
    print(f"任一生态匹配：{(gh['has_npm'] + gh['has_pypi'] > 0).sum()} 条")


if __name__ == "__main__":
    main()

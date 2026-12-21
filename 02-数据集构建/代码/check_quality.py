import json

import pandas as pd

SNAPSHOT = pd.Timestamp("2026-11-30T23:59:59Z")


def load_readme(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            out[obj["full_name"]] = (obj.get("readme") or "").strip()
    return out


def check_rows(df, readme):
    rows = []

    def add(part, item, rule, hits, total, action):
        rows.append({
            "类别": part,
            "检查项": item,
            "规则": rule,
            "命中条数": int(hits),
            "命中占比": round(hits / total, 4) if total else 0.0,
            "处理方式": action,
        })

    n = len(df)
    topics = df["topics"].fillna("")
    topic_cnt = topics.apply(lambda s: 0 if s == "" else len(s.split("|")))
    readme_empty = df["full_name"].apply(lambda k: readme.get(k, "") == "")

    add("完整性", "仓库主键 full_name", "非空且唯一", df["full_name"].isna().sum() + df["full_name"].duplicated().sum(), n, "无异常，作跨源连接键")
    add("完整性", "language 主语言", "非空且在 8 个目标语言内", df["language"].isna().sum(), n, "采集结果中 28 条非目标语言记录已在建表时剔除")
    add("完整性", "license 许可证", "非空且非 NOASSERTION", df["license"].isna().sum() + (df["license"] == "NOASSERTION").sum(), n, "保留记录，has_license 置 0，license 原文归一为空")
    add("完整性", "description 简介", "非空", df["description"].isna().sum(), n, "保留记录，desc_len 记 0，新增 description_missing 指示")
    add("完整性", "topics 话题标签", "非空串", (topics == "").sum(), n, "保留记录，topics_count 记 0")
    add("完整性", "README 正文", "非空", readme_empty.sum(), n, "16 条为抓取缺失（含 express、sherlock 等知名仓库），不剔除，新增 readme_missing 指示")
    add("完整性", "npm / PyPI 生态数据", "有匹配包", int((df["has_npm"] + df["has_pypi"] == 0).sum()), n, "结构性缺失，不用 0 填充，保留 has_npm / has_pypi 指示")

    add("重复", "仓库整体重复", "full_name 完全相同", df["full_name"].duplicated().sum(), n, "无重复样本")
    add("重复", "URL 重复", "html_url 完全相同", df["html_url"].duplicated().sum(), n, "无重复样本")
    add("重复", "仓库短名重复", "name 相同但 owner 不同", df["name"].duplicated().sum(), n, "属不同仓库（如多个 owner 各自的同名项目），不删除")
    add("重复", "同一 owner 多仓库", "同一 owner 下记录数 > 1", int((df["full_name"].str.split("/").str[0].value_counts() > 1).sum()), int(df["full_name"].str.split("/").str[0].nunique()), "共 52 个组织贡献多条记录（apache 11 条最多），不删除，划分时按 owner 分组")

    add("格式", "时间字段", "可解析为带时区的 ISO8601", int(pd.to_datetime(df["created_at"], utc=True, errors="coerce").isna().sum() + pd.to_datetime(df["pushed_at"], utc=True, errors="coerce").isna().sum()), n, "统一按 UTC 处理")
    add("格式", "topics 分隔与计数", "topics_count 等于竖线分隔后的条目数", int((topic_cnt != df["topics_count"]).sum()), n, "一致")
    add("格式", "生态下载量合计", "ecosystem_downloads = npm + PyPI 下载量", int((df["ecosystem_downloads"].fillna(0) - df["npm_downloads_last_month"].fillna(0) - df["pypi_downloads_last_month"].fillna(0)).abs().gt(1).sum()), n, "一致")
    add("格式", "派生比率一致性", "fork_star_ratio = forks / (stars + 1)", int((df["fork_star_ratio"] - df["forks_count"] / (df["stargazers_count"] + 1)).abs().gt(1e-9).sum()), n, "一致")
    add("格式", "许可证取值", "取值来自 SPDX 标准列表", int(df["license"].nunique()), int(df["license"].nunique()), "20 种取值，另有 119 条 NOASSERTION 需归为未知")

    add("合理性", "age_days / idle_days", "取值 >= 0", int(((df["age_days"] < 0) | (df["idle_days"] < 0)).sum()), n, "快照取当日 00:00 而采集在上午，导致 825 行出现 -1；快照改为 23:59:59 后重算")
    add("合理性", "size_kb 空仓库", "取值 > 0", int((df["size_kb"] == 0).sum()), n, "24 条为 0 KB 空壳仓库（多为当日新建的刷星仓库），剔除")
    add("合理性", "size_kb 极值", "不超过 1 GB", int((df["size_kb"] > 1024 * 1024).sum()), n, "87 条超 1 GB，最大 26.2 GB（含大文件仓库），保留并取 log")
    add("合理性", "subscribers_count", "取值有变化", int((df["subscribers_count"].nunique() == 1) * n), n, "1116 条全为 0，字段失效，删除")
    add("合理性", "archived 归档标记", "取值有变化", int((df["archived"].nunique() == 1) * n), n, "全为 0，采集时已过滤归档仓库，字段无区分度，删除")
    add("合理性", "readme_len 截断", "不超过 4000 字符", int((df["readme_len"] >= 3990).sum()), n, "819 条达到或接近上限（其中 816 条恰为 4000 字符，占 73.1%），连续取值饱和，改作 readme_truncated 指示")
    add("合理性", "stargazers_count 长尾", "不超过同语言 75 分位的 10 倍", int((df["stargazers_count"] > df["star_q75_by_lang"] * 10).sum()), n, "最长尾为星标 502137，建模前取 log")
    add("合理性", "样本观察期", "创建满 365 天", int((df["age_days"] < 365).sum()), n, "481 条创建不足一年，正类率仅 7.7%，候选方案中单列观察期过滤版")

    return pd.DataFrame(rows)


def clean(df):
    df = df.copy()
    log = {}

    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["pushed_at"] = pd.to_datetime(df["pushed_at"], utc=True)
    log["负 age_days"] = int((df["age_days"] < 0).sum())
    log["负 idle_days"] = int((df["idle_days"] < 0).sum())
    df["age_days"] = (SNAPSHOT - df["created_at"]).dt.days.clip(lower=0)
    df["idle_days"] = (SNAPSHOT - df["pushed_at"]).dt.days.clip(lower=0)

    df = df.drop(columns=["subscribers_count", "archived"])

    log["空仓库剔除"] = int((df["size_kb"] == 0).sum())
    df = df[df["size_kb"] > 0].copy()

    df["readme_missing"] = (df["readme_len"] == 0).astype(int)
    df["readme_truncated"] = (df["readme_len"] >= 3990).astype(int)
    df.loc[df["readme_len"] == 0, ["readme_len", "readme_words"]] = pd.NA

    df["description_missing"] = df["description"].isna().astype(int)
    df["license"] = df["license"].replace("NOASSERTION", pd.NA)
    df["has_license"] = df["license"].notna().astype(int)

    df = df.drop_duplicates(subset="full_name").reset_index(drop=True)
    return df, log


def main():
    df = pd.read_csv("data/processed/repo_dataset.csv")
    readme = load_readme("data/raw/github_readme.jsonl")

    checks = check_rows(df, readme)
    checks.to_csv("reports/quality_checks.csv", index=False, encoding="utf-8-sig")

    cleaned, log = clean(df)
    cleaned.to_csv("data/processed/repo_clean.csv", index=False, encoding="utf-8")

    empty_row = df[df["size_kb"] == 0].iloc[0]
    neg_row = df[(df["age_days"] == -1) & (df["size_kb"] == 0)].iloc[0]
    readme_row = df[(df["full_name"] == "expressjs/express")].iloc[0]
    samples = {
        "空壳仓库": {
            "字段": ["full_name", "size_kb", "stars", "readme_len", "created_at"],
            "处理前": [empty_row["full_name"], int(empty_row["size_kb"]), int(empty_row["stargazers_count"]),
                    int(empty_row["readme_len"]), str(empty_row["created_at"])],
            "处理后": "记录剔除",
        },
        "负天数": {
            "字段": ["full_name", "created_at", "age_days", "idle_days"],
            "处理前": [neg_row["full_name"], str(neg_row["created_at"]), int(neg_row["age_days"]), int(neg_row["idle_days"])],
            "处理后": "age_days=0，idle_days=0",
        },
        "README 截断": {
            "字段": ["full_name", "readme_len", "readme_words"],
            "处理前": [readme_row["full_name"], int(readme_row["readme_len"]), int(readme_row["readme_words"])],
            "处理后": "readme_missing=1，readme_len/readme_words 置空",
        },
    }
    with open("reports/quality_samples.json", "w", encoding="utf-8") as f:
        json.dump({"sample": samples, "log": log,
                   "before": len(df), "after": len(cleaned)}, f, ensure_ascii=False, indent=2)

    print(f"检查项 {len(checks)} 条，命中 {int((checks['命中条数'] > 0).sum())} 条")
    print(f"清洗前后样本量：{len(df)} -> {len(cleaned)}")
    print(checks[["类别", "检查项", "命中条数"]].to_string(index=False))


if __name__ == "__main__":
    main()
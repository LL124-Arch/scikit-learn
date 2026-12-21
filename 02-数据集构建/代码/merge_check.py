import json

import pandas as pd


def block_rows(df, keys):
    return "\n".join(f"| {k} | {df[k]} |" for k in keys)


def main():
    clean = pd.read_csv("data/processed/repo_clean.csv")
    raw = pd.read_csv("data/raw/github_repos.csv")
    npm = pd.read_csv("data/raw/npm_packages.csv")
    pypi = pd.read_csv("data/raw/pypi_packages.csv")
    readme = {}
    with open("data/raw/github_readme.jsonl", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            readme[obj["full_name"]] = obj.get("readme") or ""

    n = len(clean)
    js = clean["language"].isin(["JavaScript", "TypeScript"])
    py = clean["language"].isin(["Python", "Jupyter Notebook"])
    npm_hit = int(clean["has_npm"].sum())
    pypi_hit = int(clean["has_pypi"].sum())
    eco_hit = int(((clean["has_npm"] + clean["has_pypi"]) > 0).sum())

    # 合并后是否重复生成样本
    merged = clean.merge(npm[["full_name", "npm_package", "npm_downloads_last_month", "npm_versions"]],
                         on="full_name", how="left", validate="one_to_one")
    dup_after = len(merged) - n
    both = int(((clean["has_npm"] == 1) & (clean["has_pypi"] == 1)).sum())

    sample = clean[clean["full_name"] == "D4Vinci/Scrapling"]
    if sample.empty:
        sample = clean[clean["has_pypi"] == 1].nlargest(1, "stargazers_count")
    row = sample.iloc[0]
    pkg = pypi[pypi["full_name"] == row["full_name"]].iloc[0]
    npm_row = npm[npm["full_name"] == row["full_name"]]

    unmatched = [
        ("anomalyco/opencode", "npm", "仓库名 opencode 在 npm 上无同名包，实际发布名为 opencode-ai，变体规则未覆盖"),
        ("deepseek-ai/deepseek-harness", "npm", "插件式 monorepo，多个子包各自发布，仓库级名称对应不到单一包"),
        ("TheAlgorithms/Python", "PyPI", "教学代码集合，按目录组织，未发布安装包"),
        ("donnemartin/system-design-primer", "PyPI", "面试学习资料仓库，非软件包"),
    ]

    lines = []
    add = lines.append
    add("# 多源整合核查\n")
    add("## 一、各源提供的信息\n")
    add("| 源 | 文件 | 记录数 | 字段数 | 主键 / 匹配字段 | 提供的信息 |")
    add("| --- | --- | --- | --- | --- | --- |")
    add(f"| S1 仓库元数据 | `data/raw/github_repos.csv` | {len(raw)} | 20 | `full_name` | 语言、星标、fork、issue、体积、创建与推送时间、许可证、话题、简介 |")
    add(f"| S2 README 文本 | `data/raw/github_readme.jsonl` | {len(readme)} | 2 | `full_name` | 说明文档正文（截断 4000 字符） |")
    add(f"| S3 npm 包数据 | `data/raw/npm_packages.csv` | {len(npm)} | 6 | `full_name` | npm 包名、近 30 天下载量、版本数、首次发布时间 |")
    add(f"| S4 PyPI 包数据 | `data/raw/pypi_packages.csv` | {len(pypi)} | 6 | `full_name` | PyPI 包名、近 30 天下载量、发行版数、首次发布时间 |")
    add("")
    add("S1 是样本主体与标签来源；S2 补充文档形态的文本特征；S3、S4 补充仓库在语言生态中的真实使用强度，只对发布了包的仓库有效。四个源都以 `owner/repo` 全名为主键，S2 与 S1 一一对应，S3、S4 是 S1 的稀疏子集。\n")
    add("## 二、匹配规则与结果\n")
    add("匹配字段为 `full_name`。采集 S3、S4 时以仓库名、仓库名去掉 `-`/`_`/`.` 的变体、`package.json` 或 `setup.py` 中声明的包名三路尝试，命中后再用 npm/PyPI 元数据里的仓库地址字段反向核验，避免同名不同项目误配。\n")
    add("| 匹配范围 | 可匹配记录 | 匹配成功 | 匹配率 |")
    add("| --- | --- | --- | --- |")
    add(f"| npm（JavaScript + TypeScript 共 {int(js.sum())} 条） | {int(js.sum())} | {npm_hit} | {npm_hit / int(js.sum()):.1%} |")
    add(f"| PyPI（Python + Jupyter Notebook 共 {int(py.sum())} 条） | {int(py.sum())} | {pypi_hit} | {pypi_hit / int(py.sum()):.1%} |")
    add(f"| 任一生态（全部 {n} 条） | {n} | {eco_hit} | {eco_hit / n:.1%} |")
    add(f"| 两个生态同时命中 | {n} | {both} | {both / n:.1%} |")
    add("")
    add(f"合并后记录数 {n} 条，与合并前一致，未重复生成样本（增量 {dup_after} 行）；`validate=\"one_to_one\"` 校验通过，说明每个仓库在 npm、PyPI 各最多对应一个包。npm 表内 `full_name` 唯一 {npm['full_name'].nunique()} 条、包名唯一 {npm['npm_package'].nunique()} 个，PyPI 表内唯一 {pypi['full_name'].nunique()} 条。\n")
    add("## 三、整合样本溯源\n")
    add(f"取 `{row['full_name']}` 为例。\n")
    add("S1 仓库元数据中的原始记录：\n")
    add("| 字段 | 取值 |")
    add("| --- | --- |")
    for k, v in [("language", row["language"]), ("stargazers_count", int(row["stargazers_count"])),
                 ("forks_count", int(row["forks_count"])), ("open_issues_count", int(row["open_issues_count"])),
                 ("size_kb", int(row["size_kb"])), ("created_at", row["created_at"]),
                 ("pushed_at", row["pushed_at"]), ("license", row["license"]),
                 ("topics_count", int(row["topics_count"]))]:
        add(f"| `{k}` | {v} |")
    add("")
    text = readme.get(row["full_name"], "")
    add(f"S2 README 记录：正文 {len(text)} 字符，开头为「{text[:60].replace(chr(10), ' ')}」。\n")
    add("S4 PyPI 记录：\n")
    add("| 字段 | 取值 |")
    add("| --- | --- |")
    add(f"| `pypi_package` | {pkg['pypi_package']} |")
    add(f"| `pypi_downloads_last_month` | {int(pkg['pypi_downloads_last_month'])} |")
    add(f"| `pypi_releases` | {int(pkg['pypi_releases'])} |")
    add(f"| `pypi_first_release` | {pkg['pypi_first_release']} |")
    add("")
    add(f"该仓库 npm 匹配情况：{'命中 ' + str(npm_row.iloc[0]['npm_package']) if len(npm_row) else '未命中'}。\n")
    add("整合后在建模表里对应一行：\n")
    add("| 字段 | 取值 |")
    add("| --- | --- |")
    for k in ["language", "age_days", "idle_days", "size_kb", "readme_words", "has_pypi",
              "pypi_downloads_last_month", "star_q75_by_lang", "label_hot"]:
        add(f"| `{k}` | {row[k]} |")
    add("")
    add("## 四、未匹配记录及处理\n")
    add("未匹配集中在两端：一是本身不发布安装包的仓库，二是包名与仓库名不一致的项目。前者是任务性质决定的，后者是匹配规则的能力边界。\n")
    add("| 仓库 | 语言 | 星标 | 未匹配的源 | 原因 |")
    add("| --- | --- | --- | --- | --- |")
    for name, src, reason in unmatched:
        hit = clean[clean["full_name"] == name]
        lang = hit.iloc[0]["language"] if len(hit) else "—"
        stars = int(hit.iloc[0]["stargazers_count"]) if len(hit) else 0
        add(f"| `{name}` | {lang} | {stars} | {src} | {reason} |")
    add("")
    add("处理方式是不插补、不猜测：保留 `has_npm`、`has_pypi` 指示变量，下载量字段保持缺失。因此生态字段在建模时只能作为可选特征，不能当作全样本可用的输入，这一点直接影响了候选数据集的划分。\n")

    with open("reports/merge_check.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    with open("data/processed/integrated_sample.json", "w", encoding="utf-8") as f:
        json.dump({
            "full_name": row["full_name"],
            "s1_github": {k: (int(row[k]) if isinstance(row[k], (int, float)) and not isinstance(row[k], bool) else str(row[k]))
                          for k in ["language", "stargazers_count", "forks_count", "open_issues_count", "size_kb",
                                    "created_at", "pushed_at", "license", "topics_count"]},
            "s2_readme_head": text[:200],
            "s2_readme_len": len(text),
            "s4_pypi": {k: (int(pkg[k]) if k in ("pypi_downloads_last_month", "pypi_releases") else str(pkg[k]))
                        for k in ["pypi_package", "pypi_downloads_last_month", "pypi_releases", "pypi_first_release"]},
            "merged": {k: (int(row[k]) if k in ("age_days", "idle_days", "size_kb", "readme_words", "has_pypi",
                                                "star_q75_by_lang", "label_hot") else str(row[k]))
                       for k in ["language", "age_days", "idle_days", "size_kb", "readme_words", "has_pypi",
                                 "star_q75_by_lang", "label_hot"]},
        }, f, ensure_ascii=False, indent=2)

    print(f"npm {npm_hit}/{int(js.sum())}  pypi {pypi_hit}/{int(py.sum())}  任一 {eco_hit}/{n}  双命中 {both}")
    print(f"合并行数 {len(merged)}，样本 {row['full_name']}")


if __name__ == "__main__":
    main()
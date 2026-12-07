# 多源整合核查

## 一、各源提供的信息

| 源 | 文件 | 记录数 | 字段数 | 主键 / 匹配字段 | 提供的信息 |
| --- | --- | --- | --- | --- | --- |
| S1 仓库元数据 | `data/raw/github_repos.csv` | 1144 | 20 | `full_name` | 语言、星标、fork、issue、体积、创建与推送时间、许可证、话题、简介 |
| S2 README 文本 | `data/raw/github_readme.jsonl` | 1144 | 2 | `full_name` | 说明文档正文（截断 4000 字符） |
| S3 npm 包数据 | `data/raw/npm_packages.csv` | 71 | 6 | `full_name` | npm 包名、近 30 天下载量、版本数、首次发布时间 |
| S4 PyPI 包数据 | `data/raw/pypi_packages.csv` | 39 | 6 | `full_name` | PyPI 包名、近 30 天下载量、发行版数、首次发布时间 |

S1 是样本主体与标签来源；S2 补充文档形态的文本特征；S3、S4 补充仓库在语言生态中的真实使用强度，只对发布了包的仓库有效。四个源都以 `owner/repo` 全名为主键，S2 与 S1 一一对应，S3、S4 是 S1 的稀疏子集。

## 二、匹配规则与结果

匹配字段为 `full_name`。采集 S3、S4 时以仓库名、仓库名去掉 `-`/`_`/`.` 的变体、`package.json` 或 `setup.py` 中声明的包名三路尝试，命中后再用 npm/PyPI 元数据里的仓库地址字段反向核验，避免同名不同项目误配。

| 匹配范围 | 可匹配记录 | 匹配成功 | 匹配率 |
| --- | --- | --- | --- |
| npm（JavaScript + TypeScript 共 317 条） | 317 | 71 | 22.4% |
| PyPI（Python + Jupyter Notebook 共 209 条） | 209 | 39 | 18.7% |
| 任一生态（全部 1092 条） | 1092 | 110 | 10.1% |
| 两个生态同时命中 | 1092 | 0 | 0.0% |

合并后记录数 1092 条，与合并前一致，未重复生成样本（增量 0 行）；`validate="one_to_one"` 校验通过，说明每个仓库在 npm、PyPI 各最多对应一个包。npm 表内 `full_name` 唯一 71 条、包名唯一 71 个，PyPI 表内唯一 39 条。

## 三、整合样本溯源

取 `D4Vinci/Scrapling` 为例。

S1 仓库元数据中的原始记录：

| 字段 | 取值 |
| --- | --- |
| `language` | Python |
| `stargazers_count` | 107138 |
| `forks_count` | 11266 |
| `open_issues_count` | 20 |
| `size_kb` | 16882 |
| `created_at` | 2024-10-13 20:29:53+00:00 |
| `pushed_at` | 2026-11-29 21:54:36+00:00 |
| `license` | BSD-3-Clause |
| `topics_count` | 20 |

S2 README 记录：正文 4000 字符，开头为「Effortless Web Scraping for the Modern Web Selection methods」。

S4 PyPI 记录：

| 字段 | 取值 |
| --- | --- |
| `pypi_package` | scrapling |
| `pypi_downloads_last_month` | 1490886 |
| `pypi_releases` | 56 |
| `pypi_first_release` | 2024-10-13T22:02:19 |

该仓库 npm 匹配情况：未命中。

整合后在建模表里对应一行：

| 字段 | 取值 |
| --- | --- |
| `language` | Python |
| `age_days` | 778 |
| `idle_days` | 1 |
| `size_kb` | 16882 |
| `readme_words` | 541.0 |
| `has_pypi` | 1 |
| `pypi_downloads_last_month` | 1490886.0 |
| `star_q75_by_lang` | 90927.0 |
| `label_hot` | 1 |

## 四、未匹配记录及处理

未匹配集中在两端：一是本身不发布安装包的仓库，二是包名与仓库名不一致的项目。前者是任务性质决定的，后者是匹配规则的能力边界。

| 仓库 | 语言 | 星标 | 未匹配的源 | 原因 |
| --- | --- | --- | --- | --- |
| `anomalyco/opencode` | TypeScript | 230074 | npm | 仓库名 opencode 在 npm 上无同名包，实际发布名为 opencode-ai，变体规则未覆盖 |
| `deepseek-ai/deepseek-harness` | TypeScript | 288954 | npm | 插件式 monorepo，多个子包各自发布，仓库级名称对应不到单一包 |
| `TheAlgorithms/Python` | Python | 226555 | PyPI | 教学代码集合，按目录组织，未发布安装包 |
| `donnemartin/system-design-primer` | Python | 379782 | PyPI | 面试学习资料仓库，非软件包 |

处理方式是不插补、不猜测：保留 `has_npm`、`has_pypi` 指示变量，下载量字段保持缺失。因此生态字段在建模时只能作为可选特征，不能当作全样本可用的输入，这一点直接影响了候选数据集的划分。

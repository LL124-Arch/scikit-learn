# 开源仓库热度预测

《机器学习项目实战》课程项目。任务：仅使用仓库创建后即可公开获取的信息——GitHub 元数据、README 文本，以及仓库在所属语言生态（npm / PyPI）中的使用强度——判断该仓库能否进入同语言的高热度梯队。

- 样本：8 个主流语言的 GitHub 仓库，快照日期 2026-11-30（UTC）
- 标签：`label_hot = 1[stargazers_count >= star_q75_by_lang]`，即星标数不低于同语言样本的 75 分位
- 进度：第一次课完成选题与数据采集，第二次课完成质量检查、多源整合、探索性分析与数据集构建

## 目录

```
.
├── README.md
├── requirements.txt
├── 第一次课/                     选题论证、三源采集、初版数据集
│   ├── src/                      采集与建表脚本（5 个）
│   ├── data/raw/                 4 个原始数据文件
│   ├── data/processed/           合并表 repo_dataset.csv 及配套产物
│   └── 课题报告/开题报告-开源仓库热度预测.docx
└── 第二次课/                     质量检查、整合核查、分析、数据集
    ├── src/                      分析脚本（5 个）
    ├── data/raw/                 原始数据副本，使本目录可独立运行
    ├── data/processed/           repo_clean.csv 与溯源样本
    ├── data/candidates/          六套候选数据集 D1~D6
    ├── data/final/               dataset.csv、fields.csv、splits.csv
    ├── figures/                  六张分析图（300 dpi）
    ├── reports/                  检查结果与分析发现
    └── 数据集报告/数据集报告-开源仓库热度预测.docx
```

两个目录各自独立，脚本都以各自目录为工作目录运行。

---

## 一、第一次课：选题与数据采集

### 1.1 任务定义

课程要求做二分类，我把「热度」落成可计算的口径：在同一门语言内部，星标数处于前 25% 的仓库记为正类。按语言分别取阈值，是为了避免 Python、JavaScript 这类大语种的星标量级把 Rust、Jupyter 这类小语种全部压成负类。

### 1.2 三个数据源

| 编号 | 数据源 | 入口 | 采集范围 | 采集数量 | 用途 |
| --- | --- | --- | --- | --- | --- |
| S1 | GitHub 仓库元数据 | `api.github.com/search/repositories` | 8 个语言，分「星标序」「最近更新序」两层，限 pushed>2025-06-01、stars>=10、非 fork | 1144 条 | 主样本与标签 |
| S2 | GitHub README | `raw.githubusercontent.com` | 与 S1 同一批仓库，按默认分支尝试 README.md / readme.md / README.rst | 1144 条，非空 1128 条，截断 4000 字符 | 文本特征 |
| S3 | npm 包数据 | `registry.npmjs.org`、`api.npmjs.org/downloads` | JavaScript、TypeScript 两类共 317 条仓库 | 71 条 | 生态使用强度 |
| S4 | PyPI 包数据 | `pypi.org/pypi/<包名>/json`、`pypistats.org` | Python、Jupyter Notebook 两类共 209 条仓库 | 39 条 | 生态使用强度 |

采集只访问公开接口，未使用代理、未绕过鉴权。GitHub 未认证搜索接口限流为每分钟 10 次，脚本串行请求并留 14 秒间隔，遇 403/429 退避重试。

### 1.3 初版数据集

`第一次课/src/build_dataset.py` 把四个源合并成 1116 行 × 42 字段的建模表（`第一次课/data/processed/repo_dataset.csv`），并生成标签与标签索引。四个源之间用 `full_name`（形如 `owner/repo`）对齐，npm 与 PyPI 的关联键是仓库名去掉所有者后的包名候选；采集到的 28 条非目标语言记录在建表时已剔除。

初版探索（`第一次课/src/eda.py`）记录了三个印象：星标分布是极端长尾，均值远高于中位数；不同语言的星标量级差异很大，必须分语言看；生态数据的覆盖率明显偏低，多数仓库在 npm 或 PyPI 上找不到同名包。

本节报告：`第一次课/课题报告/开题报告-开源仓库热度预测.docx`。

---

## 二、第二次课：数据质量、整合核查与数据集构建

本节全部结论都基于第一次课采集的同一份原始数据，没有重新抓取。

### 2.1 数据盘点与质量检查

四个源共 1144 条仓库元数据、1128 条非空 README、71 条 npm 记录、39 条 PyPI 记录。元数据 20 个字段完整覆盖样本 100%，README 98.5%，简介 96.2%，许可证 81.0%，话题标签 72.8%，而 npm 与 PyPI 只有 22.4% 与 18.7%。

`第二次课/src/check_quality.py` 写了 24 条检查规则，命中 15 条，按完整性、重复、格式单位、取值合理性四类归并，结果落在 `reports/quality_checks.csv`。实际发现的问题：

| 问题 | 命中数 | 处理方式 |
| --- | --- | --- |
| `age_days`/`idle_days` 为负 | 825 行 | 建表快照取当日 00:00、采集在当日 07 时，统一改为 23:59:59 后重算，负值归零 |
| 仓库体积为 0 的空壳仓库 | 24 条 | 删除，多为采集当日创建的刷星仓库 |
| 体积超过 1 GB | 87 条 | 保留，建模取对数压缩量级 |
| README 触达 4000 字符上限 | 819 条（其中 816 条恰为 4000，占 73.1%） | 保留并加 `readme_truncated` 标记 |
| README 抓取失败 | 16 条 | 保留并加 `readme_missing` 标记 |
| 许可证缺失 | 207 条（空 88、NOASSERTION 119） | NOASSERTION 归一为空，`has_license` 置 0 |
| 简介缺失 / 话题为空 | 41 条 / 297 条 | 保留，用缺失指示字段表达 |
| 短名重复 | 15 组 | 保留，主键是 `full_name`，不构成重复记录 |
| 创建不足 365 天 | 481 条（43.1%） | 不删除，但观察期不足会让年龄变成强信号，候选方案中单列观察期过滤版 |
| 全零或恒定字段（`archived`、`subscribers_count`） | 2 列 | 删除 |

清洗后得到 **1092 行 × 43 字段**（`第二次课/data/processed/repo_clean.csv`），比合并表少 24 条。

### 2.2 多源整合核查

`第二次课/src/merge_check.py` 用 `full_name` 做主键、用包名变体做生态匹配，`validate="one_to_one"` 校验通过，合并前后行数都是 1092，没有因为匹配产生重复样本。

| 匹配方向 | 命中 | 覆盖率 |
| --- | --- | --- |
| npm（317 条候选仓库） | 71 | 22.4% |
| PyPI（209 条候选仓库） | 39 | 18.7% |
| 任一生态 | 110 | 10.1% |
| 双生态同时命中 | 0 | — |

溯源样本 `D4Vinci/Scrapling`：Python，星标 107138、fork 11266、未关闭 issue 20、体积 16882 KB、BSD-3-Clause、20 个话题、README 4000 字符，PyPI 包 `scrapling`（56 个版本、近 30 天下载 1490886），年龄 778 天、闲置 1 天，标签为 1。

未匹配的典型有四类：仓库名与包名不一致（`anomalyco/opencode` 的 npm 包实际叫 `opencode-ai`，已在 registry 核实 `opencode-ai` 存在、`opencode` 返回 404）；monorepo（`deepseek-ai/deepseek-harness`）；教学库与教程类仓库本身不发布包（`TheAlgorithms/Python`、`donnemartin/system-design-primer`）。

### 2.3 探索性分析

六个问题各配一张图，统计写在 `reports/eda_findings.csv` 与 `reports/eda_stats.json`。

**问题一：星标分布与阈值差多少。** 星标中位数 767、75 分位 44830、最大 502137、最小 10。各语言 75 分位阈值从 Jupyter 10074 到 Python 91824，最大最小相差 9.1 倍（Java 30577、C++ 38964、Rust 45944、Go 47124、JavaScript 60205、TypeScript 90108）。按语言分别定阈值是必须的。

**问题二：各语言样本是否均衡。** 样本量从 Jupyter 44 条到 Python 165 条，C++ 因剔除空壳降到 127 条。星标中位数 JavaScript 只有 199.5，TypeScript 是 2870，同为前端生态却差一个量级。

**问题三：仓库年龄与热度是什么关系。** 年龄与 log 星标正相关，r=0.50。按年龄段看高热度比例：不足 1 年 7.9%、1~2 年 19.1%、2~3 年 25.8%、3~5 年 30.2%、5 年以上 48.6%，首尾相差六倍。

**问题四：创建年份的分布是否偏移。** 2026 年创建的仓库 440 条占 40.3%，高热度比例只有 8.2%；2013—2014 年创建的都在 68% 以上；2019 到 2022 年从 36.4% 降到 21.8%，2023 年反弹到 40.7%，2025 年只有 15.5%。

**问题五：各字段覆盖率差多少。** 元数据 100%、README 98.5%、简介 96.2%、许可证 81.0%、话题 72.8%，生态字段只有两成。覆盖率断层决定了生态变量只能做补充分析，不能进主数据集。

**问题六：哪些变量与标签关联最强。** 点二列相关：fork 数（对数）0.71、未关闭 issue 数（对数）0.54、仓库年龄 0.43、体积（对数）0.22、闲置天数 0.21、话题数 0.11、README 有安装说明 0.075、简介长度 −0.078、README 词数 −0.10、fork/星标比 −0.065、每千星 issue −0.065、有许可证 0.056、README 截断 −0.007。

这些发现直接影响候选方案：观察期不足的样本让年龄变成强信号而不是项目潜力，需要单独一版只留观察期满一年的数据；fork 与 issue 是星标的下游结果，训练能拿到、预测拿不到，需要有只保留立项时刻字段的版本；生态字段覆盖率只有一成，只能单独成集。

### 2.4 六套候选数据集

标签阈值统一在 1092 条清洗后样本上按语言估计一次，D1—D5 共用同一套标签，只有 D6 改了标签口径，这样跨方案的差别只来自样本与字段。

| 方案 | 调整内容 | 依据 | 样本量 | 变化 |
| --- | --- | --- | --- | --- |
| D1 全量基线 | 不做筛选，27 个字段全保留 | 对照基准 | 1092 | 正类 25.3%，2025 年后占 49.7% |
| D2 观察期满一年 | 只保留创建满 365 天的仓库 | 不足一年的正类率仅 7.9% | 636 | 2025 年后降到 13.7%，正类升到 30.7% |
| D3 语言平衡 | 每语言最多 120 条，随机下采样 | 样本量 44~165 相差近 4 倍 | 884 | 语言上限 120，正类 29.6% |
| D4 立项特征 | 删除 fork、issue、闲置天数等累积字段，只留 18 个立项输入 | fork 与标签相关 0.71，属结果变量 | 1092 | 字段 27 降到 20，入模 18 个 |
| D5 生态子集 | 只保留 npm 或 PyPI 命中的仓库 | 生态覆盖率仅 10.1% | 110 | 语言降到 4 个，生态覆盖 100%，正类 38.2% |
| D6 中位数标签 | 阈值从 75 分位改为 50 分位 | 检验结论稳健性 | 1092 | 正类升到 50.3% |

### 2.5 最终数据集

最终取 D2 的样本范围叠加 D4 的字段方案：保留创建满 365 天的 636 条仓库，输入只留 18 个立项时刻可得的字段，标签沿用同语言 75 分位。

不选 D1 是因为近一半样本还没过观察期，它们的「不热」不代表潜力低，只是时间不够；不选 D3 是因为标签已按语言分位定义，语言之间的量纲差异在标签层面就被消掉了，再下采样会白白损失两百条记录；D5 样本只有 110 条、语言只剩 4 个，适合做补充分析而不是主集；D6 换的是业务问题，与主集互补，只能用来检验排序是否稳定。

**规模与分布**：636 行 × 24 列，18 个字段入模，正类 240 条，占 37.7%。按语言：Java 115、Python 103、C++ 84、Go 82、TypeScript 76、JavaScript 74、Rust 64、Jupyter 38；Rust 正类 51.6%，Jupyter 28.9%，其余在 31%~41%。

**划分**：按语言 × 标签分层随机切分（随机种子 42），训练 445（正类 168，37.8%）、验证 95（36，37.9%）、测试 96（36，37.5%），三组正类比例基本持平。划分记录逐行保存在 `data/final/splits.csv`。

**字段**：`data/final/fields.csv` 逐行给出类型、含义、来源与是否入模。

| 字段 | 说明 |
| --- | --- |
| `full_name` / `created_at` | 仓库全名（主键）、创建时间（UTC），非入模字段 |
| `language` / `owner_type` | 主语言、账号类型（Organization 或 User） |
| `age_days` / `size_kb` | 创建至快照的天数、仓库体积（KB，建模取对数） |
| `has_license` / `topics_count` / `desc_len` | 是否有可识别许可证、话题数、简述字符数 |
| `has_wiki` / `has_pages` / `has_discussions` | 是否开启 Wiki、Pages、Discussions |
| `readme_words` / `readme_has_install` / `readme_has_badge` | README 词数、是否给出安装命令、徽章数量 |
| `readme_truncated` / `readme_missing` / `description_missing` | README 是否触达截断上限、是否抓取失败、是否缺简介 |
| `has_npm` / `has_pypi` | 是否在 npm、PyPI 命中同名包 |
| `stargazers_count` / `star_q75_by_lang` | 快照星标数与所属语言阈值，仅用于生成标签 |
| `label_hot` / `split` | 标签、划分标记 |

本节报告：`第二次课/数据集报告/数据集报告-开源仓库热度预测.docx`。

---

## 三、如何运行

```bash
pip install -r requirements.txt
```

第一次课（原始数据已随仓库提交，复现时可跳过采集）：

```bash
cd 第一次课
python src/collect_github.py --per-lang 150   # 约 5~10 分钟，含限流退避
python src/collect_npm.py
python src/collect_pypi.py
python src/build_dataset.py
python src/eda.py
```

第二次课，按顺序执行：

```bash
cd ../第二次课
python src/check_quality.py     # → data/processed/repo_clean.csv、reports/quality_checks.csv
python src/merge_check.py       # → reports/merge_check.md、data/processed/integrated_sample.json
python src/eda_questions.py     # → figures/fig1~fig6、reports/eda_findings.csv
python src/build_candidates.py  # → data/candidates/D1~D6、reports/candidates.csv
python src/build_final.py       # → data/final/dataset.csv、fields.csv、splits.csv
```

读取最终数据集：

```python
import pandas as pd

df = pd.read_csv("data/final/dataset.csv")
train = df[df["split"] == "train"].drop(columns=["split"])
label = df["label_hot"]
```

标签阈值已随数据保存（`star_q75_by_lang` 列），读取时不需要重新计算分位数。

## 四、已知局限

1. 生态数据覆盖率低（任一生态命中 110/1092，约 10.1%）。仓库名与包名不是一一对应，当前只做同名变体匹配加元数据反向核验；`has_npm`、`has_pypi` 只能反映「有无」，不能当作下载强度的连续度量。
2. 单一快照，无法构造时间序列；后续可用 GH Archive 事件补齐月度星标增量，形成真正的增长预测。
3. 采集范围限于「已进入搜索视野的活跃项目」，且样本里 2026 年创建的仓库占四成，观察期不足，最终集据此把门槛设为创建满一年，代价是样本量减半。
4. README 截断至 4000 字符，长文档项目的文本特征会被压缩，`readme_truncated` 字段只作标记。
5. 同一组织下的多个仓库（如 apache 的 11 条）可能被分到不同集合，组织声誉属于隐性泄漏，后续可按组织分组做稳健性检验。
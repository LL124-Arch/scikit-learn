# 第二次课

本节在第一次课的原始数据上完成质量检查与清洗、多源整合核查、探索性数据分析、候选数据集比较，并确定最终数据集。产物为数据集报告 `数据集报告/数据集报告-开源仓库热度预测.docx`。

`data/raw/` 是第一次课采集结果的副本，`data/processed/repo_dataset.csv` 是第一次课生成的合并表，两者一起保证本目录可以单独运行。

## 目录

```
第二次课/
├── src/
│   ├── check_quality.py     # 质量检查、清洗、汇总规则与命中项
│   ├── merge_check.py       # 多源整合与匹配核查、溯源样本
│   ├── eda_questions.py     # 六个分析问题的统计与图表
│   ├── build_candidates.py  # 六套候选数据集的构建
│   └── build_final.py       # 最终数据集、字段说明与划分记录
├── data/raw/                # 原始数据副本（同第一次课）
├── data/processed/
│   ├── repo_dataset.csv     # 第一次课的合并表（输入）
│   ├── repo_clean.csv       # 清洗后 1092 行 × 43 字段
│   └── integrated_sample.json
├── data/candidates/         # D1~D6 六套候选数据集
├── data/final/              # dataset.csv、fields.csv、splits.csv
├── figures/                 # fig1~fig6，300 dpi
├── reports/                 # 检查结果、分析发现、候选汇总、最终集摘要
└── 数据集报告/
```

## 运行

在本目录下按顺序执行：

```bash
cd 第二次课
pip install -r ../requirements.txt

python src/check_quality.py     # → data/processed/repo_clean.csv、reports/quality_checks.csv
python src/merge_check.py       # → reports/merge_check.md、data/processed/integrated_sample.json
python src/eda_questions.py     # → figures/fig1~fig6、reports/eda_findings.csv、reports/eda_stats.json
python src/build_candidates.py  # → data/candidates/D1~D6、reports/candidates.csv
python src/build_final.py       # → data/final/dataset.csv、fields.csv、splits.csv
```

## 读取最终数据集

```python
import pandas as pd

df = pd.read_csv("data/final/dataset.csv")
train = df[df["split"] == "train"].drop(columns=["split"])
label = df["label_hot"]
```

标签阈值已随数据保存（`star_q75_by_lang` 列），读取时不需要重新计算分位数。`fields.csv` 逐行给出字段含义与是否入模，`splits.csv` 记录每个仓库所属的划分，二者共同保证切分可复现。

## 最终数据集说明

636 行、24 列，其中 18 个字段入模，1 列为标签，其余为标识与审计字段。样本限定为创建满一年、且在语言过滤后仍保留的仓库，按语言 × 标签分层随机切分为训练 445、验证 95、测试 96，正类比例分别为 37.8%、37.9%、37.5%。

| 字段 | 说明 |
| --- | --- |
| `full_name` | 仓库全名，形如 `owner/repo`，主键与跨源连接字段 |
| `created_at` | 仓库创建时间（UTC） |
| `language` | 主语言，8 个目标语言之一 |
| `owner_type` | 账号类型：Organization 或 User |
| `age_days` | 创建至快照日的天数 |
| `size_kb` | 仓库体积（KB），建模时取对数 |
| `has_license` | 是否声明可识别许可证（NOASSERTION 记为 0） |
| `topics_count` | 话题标签数量 |
| `desc_len` | 仓库简述字符数 |
| `has_wiki` / `has_pages` / `has_discussions` | 是否开启 Wiki、Pages、Discussions |
| `readme_words` | README 词数，达 4000 字符上限后不再增长 |
| `readme_has_install` | README 是否给出安装命令 |
| `readme_has_badge` | README 中徽章标记数量 |
| `readme_truncated` / `readme_missing` | README 是否触达截断上限、是否抓取失败 |
| `description_missing` | 是否缺少仓库简介 |
| `has_npm` / `has_pypi` | 是否在 npm、PyPI 命中同名包 |
| `stargazers_count` / `star_q75_by_lang` | 快照星标数与所属语言的 75 分位阈值，**仅用于生成标签** |
| `label_hot` | 标签：星标数是否不低于同语言样本的 75 分位 |
| `split` | 划分标记：`train` / `valid` / `test` |

## 已知局限

1. 生态数据覆盖率低（任一生态命中 110/1092，约 10.1%）。仓库名与包名不是一一对应，当前只做同名变体匹配 + 元数据反向核验；`has_npm`、`has_pypi` 只能反映「有无」，不能当作下载强度的连续度量。
2. 单一快照，无法构造时间序列；后续可用 GH Archive 事件补齐月度星标增量，形成真正的增长预测。
3. 采集范围限于「已进入搜索视野的活跃项目」，且样本里 2026 年创建的仓库占四成，观察期不足，最终集据此把门槛设为创建满一年，代价是样本量减半。
4. README 截断至 4000 字符，长文档项目的文本特征会被压缩，`readme_truncated` 字段只作标记。
5. 同一组织下的多个仓库（如 apache 的 11 条）可能被分到不同集合，组织声誉属于隐性泄漏，后续可按组织分组做稳健性检验。
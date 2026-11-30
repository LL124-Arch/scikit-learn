# 第一次课

本节完成选题论证、三源数据采集与初版数据集。产物为开题报告 `课题报告/开题报告-开源仓库热度预测.docx`。

## 目录

```
第一次课/
├── src/
│   ├── collect_github.py   # 数据源一：仓库元数据 + README
│   ├── collect_npm.py      # 数据源二：npm 包与下载量
│   ├── collect_pypi.py     # 数据源三：PyPI 包与下载量
│   ├── build_dataset.py    # 合并、清洗、生成标签
│   └── eda.py              # 初步数据探索
├── data/raw/               # 原始采集结果（不修改）
│   ├── github_repos.csv        1144 行 × 20 字段
│   ├── github_readme.jsonl     1144 条，非空 1128 条
│   ├── npm_packages.csv        71 行
│   └── pypi_packages.csv       39 行
├── data/processed/         # 合并后的建模表与统计
│   ├── repo_dataset.csv        1116 行 × 42 字段
│   ├── label_index.csv
│   ├── eda_summary.md
│   └── sample_record.json
└── 课题报告/
```

## 运行

在本目录下执行（原始数据已随仓库提交，复现时可跳过采集）：

```bash
cd 第一次课
pip install -r ../requirements.txt

python src/collect_github.py --per-lang 150   # 约 5~10 分钟，含限流退避
python src/collect_npm.py
python src/collect_pypi.py
python src/build_dataset.py
python src/eda.py
```

采集脚本只访问公开接口，未使用代理、未绕过鉴权；GitHub 未认证搜索接口限流为每分钟 10 次，脚本串行请求并留 14 秒间隔，遇 403/429 退避重试。

## 采集范围

| 编号 | 数据源 | 采集范围 |
| --- | --- | --- |
| S1 | GitHub 仓库元数据 | 8 个语言，分「星标序」「最近更新序」两层，限 pushed>2025-06-01、stars>=10、非 fork |
| S2 | GitHub README | 与 S1 同一批仓库，按默认分支尝试 README.md / readme.md / README.rst |
| S3 | npm 包数据 | JavaScript、TypeScript 两类共 317 条仓库 |
| S4 | PyPI 包数据 | Python、Jupyter Notebook 两类共 209 条仓库 |

快照日期：2026-11-30（UTC）。标签 `label_hot` 在 `build_dataset.py` 中按语言 75 分位生成，定义见仓库根目录 README。
# 开源仓库热度预测

《机器学习项目实战》课程项目。目标：仅使用仓库创建后即可公开获取的信息——GitHub 元数据、README 文本，以及仓库在所属语言生态（npm / PyPI）中的真实使用强度——判断该仓库能否进入同语言的高热度梯队。

项目分四节课推进：第一节课完成选题论证与数据采集，输出开题报告与可复现的初版数据集；数据清洗与特征工程、多模型对比、工具化与结项在三节课内依次完成。

## 一、当前进度

| 阶段 | 内容 | 状态 |
| --- | --- | --- |
| 第一节课 | 选题论证、三源数据采集、初版数据集与统计 | 已完成 |
| 第二节课 | 数据清洗、特征工程、数据探索报告与基线模型 | 计划中 |
| 第三节课 | 多模型对比、调优与消融实验 | 计划中 |
| 第四节课 | 查询工具实现、误差分析与结项报告 | 计划中 |

数据快照日期：2026-11-30（UTC）。

## 二、数据源

| 编号 | 数据源 | 入口 | 采集范围 | 采集数量 | 用途 |
| --- | --- | --- | --- | --- | --- |
| S1 | GitHub 仓库元数据 | `api.github.com/search/repositories` | 8 个语言，分「星标序」「最近更新序」两层，限 pushed>2025-06-01、stars>=10、非 fork | 1144 条（清洗后 1116） | 主样本与标签 |
| S2 | GitHub README | `raw.githubusercontent.com` | 与 S1 同一批仓库，按默认分支尝试 README.md / readme.md / README.rst | 1100 条非空文本（截断至 4000 字符） | 文本特征 |
| S3 | npm 包数据 | `registry.npmjs.org`、`api.npmjs.org/downloads` | JavaScript、TypeScript 两类共 317 条仓库 | 71 条 | 生态使用强度 |
| S4 | PyPI 包数据 | `pypi.org/pypi/<包名>/json`、`pypistats.org` | Python、Jupyter Notebook 两类共 210 条仓库 | 39 条 | 生态使用强度 |

## 三、目录结构

```
.
├── README.md
├── requirements.txt
├── docs/
│   └── 开题报告-开源仓库热度预测.docx
├── src/
│   ├── collect_github.py   # 数据源一：仓库元数据 + README
│   ├── collect_npm.py      # 数据源二：npm 包与下载量
│   ├── collect_pypi.py     # 数据源三：PyPI 包与下载量
│   ├── build_dataset.py    # 合并、清洗、生成标签
│   └── eda.py              # 初步数据探索
└── data/
    ├── raw/                # 原始采集结果（不修改）
    │   ├── github_repos.csv
    │   ├── github_readme.jsonl
    │   ├── npm_packages.csv
    │   └── pypi_packages.csv
    └── processed/          # 合并后的建模表与统计
        ├── repo_dataset.csv
        ├── label_index.csv
        ├── eda_summary.md
        └── sample_record.json
```

## 四、运行方式

```bash
pip install -r requirements.txt

python src/collect_github.py --per-lang 150   # 约 5~10 分钟，含限流退避
python src/collect_npm.py
python src/collect_pypi.py
python src/build_dataset.py
python src/eda.py
```

采集脚本只访问公开接口，未使用代理、未绕过鉴权；GitHub 未认证搜索接口限流为每分钟 10 次，脚本串行请求并留 14 秒间隔，遇 403/429 退避重试。

## 五、数据字典（`data/processed/repo_dataset.csv`）

| 字段 | 说明 |
| --- | --- |
| `full_name` | 仓库全名，形如 `owner/repo`，跨源连接键 |
| `language` | 主语言（8 个主语言之一） |
| `stargazers_count` / `forks_count` | 快照时刻的星标数、fork 数，**仅用于构造标签，不作为特征** |
| `created_at` / `pushed_at` | 创建时间、最近推送时间（UTC） |
| `age_days` / `idle_days` | 创建至快照的天数、最近推送至快照的天数 |
| `size_kb` | 仓库体积 |
| `license` / `has_license` | `license` 字段原文；`has_license` 表示字段非空且可识别（NOASSERTION 记为 0） |
| `topics` / `topics_count` | 话题标签原文与数量 |
| `readme_len` / `readme_words` | README 字符数与词数（截断至 4000 字符） |
| `readme_has_install` | README 是否给出版本安装命令 |
| `npm_package` / `npm_downloads_last_month` / `npm_versions` | npm 匹配结果、近 30 天下载量、发布版本数 |
| `pypi_package` / `pypi_downloads_last_month` / `pypi_releases` | PyPI 匹配结果、近 30 天下载量、发布版本数 |
| `has_npm` / `has_pypi` / `ecosystem_downloads` | 生态匹配指示与合计下载量 |
| `label_hot` | 标签：星标数是否不低于同语言样本的 75 分位 |

标签定义：`label_hot = 1[stars >= quantile_75(该语言)]`。样本正类比例 25.3%（282/1116）。

## 六、已知局限

1. 生态数据覆盖率低（任一生态命中 110/1116，约 9.9%）。仓库名与包名不是一一对应，当前只做同名变体匹配 + 元数据反向核验，后续需扩充映射规则或人工校验名单。
2. 单一快照，无法构造时间序列；后续可用 GH Archive 事件补齐月度星标增量，形成真正的增长预测。
3. 采集范围限于「已进入搜索视野的活跃项目」，结论不能外推到长期无人维护的新仓库。
4. README 截断至 4000 字符，长文档项目的文本特征会被压缩。

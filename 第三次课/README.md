# 第三次课

本节沿用第二次课确定的最终数据集，完成建模任务定义、参照方法与六种机器学习方法的初始比较、参数调整、数据方案比较、案例分析、模型改进、稳定性检验与最终测试，并保存入选模型。产物为建模实验报告 `建模实验报告/建模实验报告-开源仓库热度预测.docx`。

`data/input/` 是第二次课最终数据集的副本（`dataset.csv`、`fields.csv`、`splits.csv`、`dataset_info.json`），另加 `D1_全量基线.csv` 供数据方案比较使用，本目录可以单独运行。

## 目录

```
第三次课/
├── src/
│   ├── common.py             # 数据读取、特征编码、评价指标等公共函数
│   ├── compare_models.py     # 参照方法与六个模型的默认参数比较
│   ├── tune_params.py        # 随机森林、梯度提升树、逻辑回归的参数网格
│   ├── compare_data.py       # 五套数据方案的对照
│   ├── analyze_cases.py      # 验证集逐样本结果、分组表现与代表案例
│   ├── improve_model.py      # 三项改进及其对照
│   ├── check_stability.py    # 两套方案重新抽样五轮的稳定性检验
│   ├── final_model.py        # 确定方案、测试集评价、保存模型
│   ├── make_figures.py       # fig1~fig6，300 dpi
│   ├── make_report.py        # 读取各步结果表生成建模实验报告 DOCX
│   └── predict_demo.py       # 加载已保存模型做预测示例
├── data/input/               # 第二次课最终数据集副本与 D1 全量基线
├── models/
│   ├── rf_hot_model.joblib   # 入选模型（含预处理流水线）
│   └── model_card.json       # 训练样本、字段、指标、用途与局限
├── figures/                  # fig1~fig6
├── reports/                  # 各步结果表、逐样本预测、测试集指标
└── 建模实验报告/
```

## 运行

在本目录下按顺序执行：

```bash
cd 第三次课
pip install -r ../requirements.txt

python src/compare_models.py    # → reports/model_comparison.csv、valid_predictions_initial.csv
python src/tune_params.py       # → reports/tuning_results.csv、tuning_best.json
python src/compare_data.py      # → reports/data_scheme_comparison.csv
python src/analyze_cases.py     # → reports/valid_cases.csv、case_group_performance.csv
python src/improve_model.py     # → reports/improvement_comparison.csv
python src/check_stability.py   # → reports/stability_rounds.csv、stability_summary.csv
python src/final_model.py       # → models/rf_hot_model.joblib、reports/test_*.csv
python src/make_figures.py      # → figures/fig1~fig6
python src/make_report.py       # → 建模实验报告/建模实验报告-开源仓库热度预测.docx
```

## 主要结果

| 环节 | 结果 |
| --- | --- |
| 参照方法 | 多数类预测，验证集 F1 为 0，准确率 0.621 |
| 初始比较（默认参数） | 验证集 F1 最高为决策树 0.568；PR-AUC 最高为支持向量机 0.664，随机森林 0.647 |
| 参数调整 | 随机森林 500 棵树、不限制深度、叶节点最小 1 样本，验证集 F1 0.615、PR-AUC 0.683 |
| 数据方案 | 初始 636 条方案最好，扩容训练集、删 README 文本、删语言、剔除 README 缺失样本均使 F1 下降 0.067~0.084 |
| 案例分析 | 验证集漏判 16 个、误判 9 个；Jupyter Notebook 与 Python 表现最差，F1 分别为 0 与 0.29 |
| 模型改进 | 精简字段加类别权重使 F1 升到 0.623、PR-AUC 升到 0.712，但重新抽样五轮只赢 1 轮，未保留 |
| 稳定性 | 调参后随机森林 F1 0.548±0.053，改进方案 0.540±0.045，两者优劣在轮次间会翻转 |
| 最终测试 | 随机森林在 96 条测试集上准确率 0.729、F1 0.581、ROC-AUC 0.754、PR-AUC 0.666 |

## 使用已保存的模型

```python
import joblib
import numpy as np
import pandas as pd

pipe = joblib.load("models/rf_hot_model.joblib")
df = pd.read_csv("data/input/dataset.csv")
df["size_kb_log"] = np.log1p(df["size_kb"])
prob = pipe.predict_proba(df)[:, 1]        # 达到同语言前 25% 热度的概率
hot = prob >= 0.5
```

模型是带预处理流水线的完整对象，输入字段与 `model_card.json` 中的 `输入字段` 一致即可，不需要另外做独热编码或标准化。

## 已知局限

1. 训练样本只有 445 条，验证集 95 条，单次 F1 的波动约 0.05；验证集上 0.01~0.05 的差距不足以判定方案优劣，故用重新抽样五轮的方式复核。
2. 标签为「星标数不低于同语言 75 分位」，阈值附近的样本本身难以区分，如 vite 84209 与门槛 90108、html5-boilerplate 57707 与门槛 60205，模型对这类样本的判定接近随机。
3. Jupyter Notebook 全样本仅 38 条、验证集 6 条，模型几乎学不到该语言的模式，验证集 F1 为 0。
4. 语言之间星标尺度差异近 9 倍，模型依赖语言独热项和绝对数值，缺乏语言内可比特征；加入语言内相对特征后验证集未改善，说明当前样本量下难以稳定利用。
5. 脚本按 `requirements.txt` 的版本运行；若换成更早的 pandas、scikit-learn 重跑，概率末位与逐样本表的并列顺序会有细微差别，汇总指标不受影响。

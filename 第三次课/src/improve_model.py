import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import f1_score

from common import (SEED, LABEL, feature_cols, build_preprocessor, get_scores,
                    evaluate, load_split, save_csv)

BASE = dict(n_estimators=500, max_depth=None, min_samples_leaf=1, random_state=SEED, n_jobs=-1)
WEIGHT = {**BASE, "class_weight": "balanced_subsample"}
DROP = ("readme_has_badge", "readme_truncated", "has_discussions", "description_missing")
WATCH = ["NirDiamant/RAG_Techniques", "fchollet/deep-learning-with-python-notebooks", "deepseek-ai/DeepSeek-V3",
         "harry0703/MoneyPrinterTurbo", "enonic/xp", "vitejs/vite", "h5bp/html5-boilerplate"]


def fit(tr, va, num, bin_, cat, params):
    cols = num + bin_ + cat
    pipe = Pipeline([("prep", build_preprocessor(num, bin_, cat, scale=False)),
                     ("model", RandomForestClassifier(**params))])
    pipe.fit(tr[cols], tr[LABEL])
    return pipe, get_scores(pipe, va[cols])


def cv_threshold(num, bin_, cat, train, params):
    cols = num + bin_ + cat
    oof = np.zeros(len(train))
    for tri, tei in StratifiedKFold(5, shuffle=True, random_state=SEED).split(train[cols], train[LABEL]):
        pipe = Pipeline([("prep", build_preprocessor(num, bin_, cat, scale=False)),
                         ("model", RandomForestClassifier(**params))])
        pipe.fit(train[cols].iloc[tri], train[LABEL].iloc[tri])
        oof[tei] = get_scores(pipe, train[cols].iloc[tei])
    grid = np.arange(0.20, 0.81, 0.01)
    scores = [f1_score(train[LABEL], (oof >= t).astype(int), zero_division=0) for t in grid]
    return float(grid[int(np.argmax(scores))]), round(float(max(scores)), 4)


def main():
    train, valid, _ = load_split()
    num, bin_, cat = feature_cols()
    num_s = [c for c in num if c not in DROP]
    bin_s = [c for c in bin_ if c not in DROP]
    y_va = valid[LABEL].values

    rows, probs = [], {}

    _, p0 = fit(train, valid, num, bin_, cat, BASE)
    probs["B0 调参后基线"] = p0
    rows.append({"方案": "B0 调参后基线", "改动内容": "随机森林 500 棵树，18 个字段，阈值 0.5", **evaluate(y_va, p0)})

    _, p1 = fit(train, valid, num, bin_, cat, WEIGHT)
    probs["I1 类别权重"] = p1
    rows.append({"方案": "I1 类别权重", "改动内容": "class_weight=balanced_subsample，其余不变", **evaluate(y_va, p1)})

    thr, oof_f1 = cv_threshold(num, bin_, cat, train, BASE)
    _, p2 = fit(train, valid, num, bin_, cat, BASE)
    rows.append({"方案": "I2 调整判定阈值", "改动内容": f"阈值 0.5→{thr:.2f}，由训练集 5 折交叉验证选出（OOF F1={oof_f1}）",
                 **evaluate(y_va, p2, threshold=thr)})
    probs["I2 调整判定阈值"] = p2

    _, p3 = fit(train, valid, num_s, bin_s, cat, WEIGHT)
    probs["I3 精简字段+类别权重"] = p3
    rows.append({"方案": "I3 精简字段+类别权重", "改动内容": "删去重要性低于 0.03 的 4 个字段，并启用类别权重",
                 **evaluate(y_va, p3)})

    res = pd.DataFrame(rows)
    save_csv(res.round(4), "improvement_comparison.csv")
    print(res[["方案", "准确率", "精确率", "召回率", "F1", "ROC_AUC", "PR_AUC", "TP", "FP", "FN"]].to_string(index=False))

    watch = valid["full_name"].isin(WATCH).values
    tbl = pd.DataFrame({"仓库": valid.loc[watch, "full_name"].values, "真实标签": valid.loc[watch, LABEL].values})
    for name, p in probs.items():
        tbl[name] = np.round(p[watch], 3)
    save_csv(tbl, "case_watch_after_improve.csv")
    print(tbl.to_string(index=False))
    print("CV 阈值", thr, "OOF F1", oof_f1)


if __name__ == "__main__":
    main()

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import f1_score

from common import (SEED, LABEL, feature_cols, build_preprocessor, get_scores,
                    evaluate, load_split, save_csv, save_json)

BASE = dict(n_estimators=500, max_depth=None, min_samples_leaf=1, random_state=SEED, n_jobs=-1)
DROP = ("readme_has_badge", "readme_truncated", "has_discussions", "description_missing")
SEEDS = [1, 2, 3, 4, 5]


def run_once(tr, va, num, bin_, cat, params):
    cols = num + bin_ + cat
    pipe = Pipeline([("prep", build_preprocessor(num, bin_, cat, scale=False)),
                     ("model", RandomForestClassifier(**params))])
    pipe.fit(tr[cols], tr[LABEL])
    return get_scores(pipe, va[cols])


def main():
    train, valid, _ = load_split()
    pool = pd.concat([train, valid], ignore_index=True)
    num, bin_, cat = feature_cols()
    num_s = [c for c in num if c not in DROP]
    bin_s = [c for c in bin_ if c not in DROP]
    strat = pool["language"].astype(str) + "_" + pool[LABEL].astype(str)

    rows = []
    for seed in SEEDS:
        tr, va = train_test_split(pool, test_size=95, random_state=seed, stratify=strat)
        for name, nu, bi, params in (
            ("A 调参后随机森林", num, bin_, BASE),
            ("B 精简字段+类别权重", num_s, bin_s, {**BASE, "class_weight": "balanced_subsample"}),
        ):
            prob = run_once(tr, va, nu, bi, cat, params)
            met = evaluate(va[LABEL].values, prob)
            rows.append({"轮次": seed, "方案": name, "训练样本": len(tr), "验证样本": len(va), **met})
            print(f"seed={seed} {name} F1={met['F1']:.4f} PR={met['PR_AUC']:.4f}")

    res = pd.DataFrame(rows)
    save_csv(res.round(4), "stability_rounds.csv")

    pivot = res.pivot(index="轮次", columns="方案", values="F1")
    diff = (pivot["B 精简字段+类别权重"] - pivot["A 调参后随机森林"]).round(4)
    summary = []
    for name, g in res.groupby("方案"):
        summary.append({"方案": name, "F1 均值": round(g["F1"].mean(), 4), "F1 标准差": round(g["F1"].std(ddof=1), 4),
                        "F1 最低": round(g["F1"].min(), 4), "F1 最高": round(g["F1"].max(), 4),
                        "PR_AUC 均值": round(g["PR_AUC"].mean(), 4), "PR_AUC 标准差": round(g["PR_AUC"].std(ddof=1), 4),
                        "ROC_AUC 均值": round(g["ROC_AUC"].mean(), 4)})
    summ = pd.DataFrame(summary)
    save_csv(summ, "stability_summary.csv")
    print(summ.to_string(index=False))
    print("逐轮 F1 差（B - A）：", diff.to_dict())
    print("B 胜出轮数：", int((diff > 0).sum()), "/5")

    save_json({"差": diff.to_dict(), "B胜出轮数": int((diff > 0).sum()),
               "F1均值差": round(float(diff.mean()), 4)}, "reports/stability_note.json")


if __name__ == "__main__":
    main()

import itertools

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier

from common import (SEED, LABEL, feature_cols, make_pipeline, get_scores, evaluate,
                    load_split, save_csv, save_json)

GRIDS = {
    "随机森林": {
        "cls": RandomForestClassifier,
        "scale": False,
        "grid": {"n_estimators": [200, 500], "max_depth": [None, 8, 12], "min_samples_leaf": [1, 3, 5]},
    },
    "梯度提升树": {
        "cls": GradientBoostingClassifier,
        "scale": False,
        "grid": {"n_estimators": [100, 200], "learning_rate": [0.05, 0.1], "max_depth": [2, 3], "subsample": [1.0, 0.8]},
    },
    "逻辑回归": {
        "cls": LogisticRegression,
        "scale": True,
        "grid": {"alpha": [20, 5, 1, 0.2]},
        "fixed": {"max_iter": 2000},
    },
}


def label_of(params):
    if not params:
        return "初始参数"
    return "，".join(f"{k}={v}" for k, v in params.items())


def main():
    train, valid, _ = load_split()
    num, bin_, cat = feature_cols()
    X_tr, y_tr = train[num + bin_ + cat], train[LABEL]
    X_va, y_va = valid[num + bin_ + cat], valid[LABEL]

    rows, best = [], {}
    for name, cfg in GRIDS.items():
        keys = list(cfg["grid"])
        combos = [dict(zip(keys, v)) for v in itertools.product(*[cfg["grid"][k] for k in keys])]
        for i, params in enumerate([{}] + combos, start=0):
            fixed = dict(cfg.get("fixed", {}))
            model = cfg["cls"](random_state=SEED, **fixed, **params) if name != "逻辑回归" else cfg["cls"](**fixed, **params)
            pipe = make_pipeline(model, num, bin_, cat, cfg["scale"])
            pipe.fit(X_tr, y_tr)
            met = evaluate(y_va.values, get_scores(pipe, X_va))
            rows.append({"模型": name, "组别": "初始参数" if i == 0 else f"参数组 {i}",
                         "参数": label_of(params), **met})
        sub = pd.DataFrame(rows)
        sub = sub[sub["模型"] == name]
        top = sub.sort_values(["F1", "PR_AUC"], ascending=False, kind="mergesort").iloc[0]
        best[name] = {"参数": top["参数"], "F1": round(float(top["F1"]), 4),
                      "PR_AUC": round(float(top["PR_AUC"]), 4), "ROC_AUC": round(float(top["ROC_AUC"]), 4),
                      "召回率": round(float(top["召回率"]), 4), "精确率": round(float(top["精确率"]), 4)}
        print(f"--- {name} 共 {len(sub)} 组，最佳：{top['参数']}  F1={top['F1']:.4f}  PR_AUC={top['PR_AUC']:.4f}")

    res = pd.DataFrame(rows)
    save_csv(res.round(4), "tuning_results.csv")
    save_json(best, "reports/tuning_best.json")
    print(json_dump(best))


def json_dump(obj):
    return pd.Series({k: v["参数"] for k, v in obj.items()}).to_string()


if __name__ == "__main__":
    main()

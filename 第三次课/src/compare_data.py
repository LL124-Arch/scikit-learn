import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from common import (SEED, LABEL, DATA, feature_cols, make_pipeline, get_scores,
                    evaluate, load_frame, load_split, save_csv)

PARAMS = dict(n_estimators=500, max_depth=None, min_samples_leaf=1, random_state=SEED, n_jobs=-1)


def main():
    df = load_frame()
    train, valid, test = load_split()
    y_va = valid[LABEL].values
    holdout = set(valid["full_name"]) | set(test["full_name"])

    d1 = pd.read_csv(DATA / "D1_全量基线.csv")
    d1["size_kb_log"] = np.log1p(d1["size_kb"])
    extra = d1[~d1["full_name"].isin(holdout)].reset_index(drop=True)

    schemes = []
    num, bin_, cat = feature_cols()
    schemes.append(("S1 初始方案", train, "636 条样本，18 个入模字段，训练集 445 条", num, bin_, cat))
    schemes.append(("S2 训练集扩容", extra, "训练集并入未进入最终集的 456 条清洗样本，共 901 条", num, bin_, cat))
    num_t, bin_t, cat_t = feature_cols(drop_text=True)
    schemes.append(("S3 去掉 README 文本", train, "删去 README 词数、徽章、安装命令、截断、缺失 5 个字段", num_t, bin_t, cat_t))
    num_l, bin_l, cat_l = feature_cols(drop_lang=True)
    schemes.append(("S4 去掉语言类别", train, "不再按语言做独热编码，只保留其余 17 个字段", num_l, bin_l, cat_l))
    sub = train[train["readme_missing"] == 0].reset_index(drop=True)
    schemes.append(("S5 剔除 README 缺失", sub, f"训练集从 {len(train)} 条减为 {len(sub)} 条", num, bin_, cat))

    rows = []
    for name, tr, note, nu, bi, ca in schemes:
        X_tr = tr.reset_index(drop=True)
        pipe = make_pipeline(RandomForestClassifier(**PARAMS), nu, bi, ca, scale=False)
        pipe.fit(X_tr[nu + bi + ca], X_tr[LABEL])
        met = evaluate(y_va, get_scores(pipe, valid[nu + bi + ca]))
        rows.append({"方案": name, "调整内容": note, "训练样本": len(X_tr), "字段数": len(nu) + len(bi) + len(ca), **met})
        print(f"{name}  n_train={len(X_tr)}  F1={met['F1']:.4f}  PR_AUC={met['PR_AUC']:.4f}")

    res = pd.DataFrame(rows)
    base = res.loc[0, "F1"]
    res["F1 变化"] = (res["F1"] - base).round(4)
    save_csv(res.round(4), "data_scheme_comparison.csv")


if __name__ == "__main__":
    main()

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score

from common import (SEED, LABEL, feature_cols, make_pipeline, get_scores,
                    evaluate, load_split, save_csv, save_json)

PARAMS = dict(n_estimators=500, max_depth=None, min_samples_leaf=1, random_state=SEED, n_jobs=-1)

RAW = ["full_name", "language", "stargazers_count", "star_q75_by_lang", "age_days", "size_kb",
       "readme_words", "readme_missing", "readme_has_badge", "has_npm", "has_pypi", "topics_count"]


def group_table(df, by, title):
    rows = []
    for key, g in df.groupby(by):
        y = g["真实标签"].values
        rows.append({"分组": f"{title}={key}", "样本": len(g), "正类": int(sum(y)),
                     "F1": round(f1_score(y, g["预测标签"], zero_division=0), 4),
                     "命中率": round(g["是否正确"].mean(), 4),
                     "平均概率": round(g["预测概率"].mean(), 4)})
    return pd.DataFrame(rows)


def main():
    train, valid, _ = load_split()
    num, bin_, cat = feature_cols()
    cols = num + bin_ + cat
    pipe = make_pipeline(RandomForestClassifier(**PARAMS), num, bin_, cat, scale=False)
    pipe.fit(train[cols], train[LABEL])
    prob = get_scores(pipe, valid[cols])

    out = valid[RAW].copy()
    out["真实标签"] = valid[LABEL].values
    out["预测概率"] = np.round(prob, 4)
    out["预测标签"] = (prob >= 0.5).astype(int)
    out["是否正确"] = (out["真实标签"] == out["预测标签"]).astype(int)
    out = out.sort_values(["预测概率", "full_name"], ascending=[True, True],
                          kind="mergesort").reset_index(drop=True)
    save_csv(out, "valid_cases.csv")

    groups = pd.concat([group_table(out, "language", "语言"), group_table(out, "readme_missing", "README 缺失"),
                        group_table(out, "has_npm", "npm 命中")], ignore_index=True)
    save_csv(groups, "case_group_performance.csv")
    print(groups.to_string(index=False))

    fn = out[(out["真实标签"] == 1) & (out["预测标签"] == 0)].sort_values("预测概率")
    fp = out[(out["真实标签"] == 0) & (out["预测标签"] == 1)].sort_values("预测概率", ascending=False)
    print("\n漏判正类", len(fn), "误判负类", len(fp))
    print(fn.head(4)[["full_name", "language", "stargazers_count", "age_days", "size_kb", "readme_words", "预测概率"]].to_string(index=False))
    print(fp.head(4)[["full_name", "language", "stargazers_count", "age_days", "size_kb", "readme_words", "readme_has_badge", "预测概率"]].to_string(index=False))

    jup = out[out["language"] == "Jupyter Notebook"].sort_values("预测概率", ascending=False)
    print(jup[["full_name", "stargazers_count", "star_q75_by_lang", "预测概率", "真实标签", "预测标签"]].to_string(index=False))
    save_json({"valid": len(out), "漏判": len(fn), "误判": len(fp),
               "整体F1": round(f1_score(out["真实标签"], out["预测标签"]), 4)}, "reports/case_summary.json")


if __name__ == "__main__":
    main()

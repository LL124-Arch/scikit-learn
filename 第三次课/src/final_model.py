import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import f1_score, precision_recall_curve

from common import (ROOT, MODELS, SEED, LABEL, feature_cols, build_preprocessor, get_scores,
                    evaluate, load_frame, load_split, save_csv, save_json)

BASE = dict(n_estimators=500, max_depth=None, min_samples_leaf=1, random_state=SEED, n_jobs=-1)
DROP = ("readme_has_badge", "readme_truncated", "has_discussions", "description_missing")
RAW_KEEP = ["full_name", "language", "stargazers_count", "star_q75_by_lang", "age_days", "size_kb",
            "readme_words", "readme_missing", "has_npm", "has_pypi"]


def pick_scheme():
    note = json.loads((ROOT / "reports" / "stability_note.json").read_text(encoding="utf-8"))
    summ = pd.read_csv(ROOT / "reports" / "stability_summary.csv")
    f1 = dict(zip(summ["方案"], summ["F1 均值"]))
    a, b = "A 调参后随机森林", "B 精简字段+类别权重"
    if note["B胜出轮数"] >= 4 and f1[b] - f1[a] > 0.01:
        return b, "B", note
    return a, "A", note


def main():
    train, valid, test = load_split()
    pool = pd.concat([train, valid], ignore_index=True)
    num, bin_, cat = feature_cols()
    name, tag, note = pick_scheme()
    if tag == "B":
        num = [c for c in num if c not in DROP]
        bin_ = [c for c in bin_ if c not in DROP]
        params = {**BASE, "class_weight": "balanced_subsample"}
    else:
        params = BASE
    cols = num + bin_ + cat
    print(f"入选方案：{name}（稳定性检验中 B 胜出 {note['B胜出轮数']}/5 轮，均值差 {note['F1均值差']}）")

    pipe = Pipeline([("prep", build_preprocessor(num, bin_, cat, scale=False)),
                     ("model", RandomForestClassifier(**params))])
    pipe.fit(pool[cols], pool[LABEL])

    prob = get_scores(pipe, test[cols])
    met = evaluate(test[LABEL].values, prob)
    print("测试集：", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in met.items()})

    MODELS.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, MODELS / "rf_hot_model.joblib")

    out = test[RAW_KEEP].copy()
    out["真实标签"] = test[LABEL].values
    out["预测概率"] = np.round(prob, 4)
    out["预测标签"] = (prob >= 0.5).astype(int)
    out["是否正确"] = (out["真实标签"] == out["预测标签"]).astype(int)
    out = out.sort_values(["预测概率", "full_name"], ascending=[False, True], kind="mergesort")
    save_csv(out, "test_predictions.csv")

    by_lang = []
    for lang, g in out.groupby("language"):
        by_lang.append({"语言": lang, "样本": len(g), "正类": int(g["真实标签"].sum()),
                        "F1": round(f1_score(g["真实标签"], g["预测标签"], zero_division=0), 4),
                        "命中率": round(g["是否正确"].mean(), 4),
                        "平均概率": round(g["预测概率"].mean(), 4)})
    save_csv(pd.DataFrame(by_lang), "test_by_language.csv")

    pr_p, pr_r, _ = precision_recall_curve(test[LABEL].values, prob)
    save_csv(pd.DataFrame({"召回率": np.round(pr_r, 4), "精确率": np.round(pr_p, 4)}), "test_pr_curve.csv")

    card = {
        "模型": "随机森林（500 棵树，不限制深度，叶节点最小 1 样本）",
        "方案": name,
        "文件": "models/rf_hot_model.joblib",
        "训练样本": int(len(pool)),
        "训练集划分": "train 445 条 + valid 95 条合并重训，test 96 条留作最终测试",
        "输入字段": cols,
        "输出": "label_hot 为正类的概率，阈值 0.5",
        "测试集指标": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in met.items()},
        "运行环境": {"scikit-learn": sklearn.__version__, "python": "3.13"},
        "用途": "仓库立项或早期推广时，按已有元数据与 README 判断是否可能达到同语言前 25% 热度",
        "局限": "样本仅 636 条、8 种语言；Jupyter Notebook 仅 38 条，几乎无法学习；标签在 75 分位附近本身模糊",
        "阈值": 0.5,
        "随机种子": SEED,
    }
    save_json(card, MODELS / "model_card.json")
    save_json({k: (round(v, 4) if isinstance(v, float) else v) for k, v in met.items()}, "reports/final_test_metrics.json")
    print("模型已保存 models/rf_hot_model.joblib")


if __name__ == "__main__":
    main()

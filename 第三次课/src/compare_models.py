from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.naive_bayes import GaussianNB

from common import (SEED, LABEL, feature_cols, make_pipeline, get_scores, evaluate,
                    load_split, save_csv)

MODELS = [
    ("M0", "多数类参照", "DummyClassifier 取训练集最常见的类别", DummyClassifier(strategy="most_frequent"), True),
    ("M1", "逻辑回归", "lbfgs，L2，C=1，最大迭代 2000", LogisticRegression(max_iter=2000, random_state=SEED), True),
    ("M2", "K 近邻", "k=5，欧氏距离，距离加权关闭", KNeighborsClassifier(), True),
    ("M3", "决策树", "不限制深度，Gini 不纯度", DecisionTreeClassifier(random_state=SEED), False),
    ("M4", "随机森林", "200 棵树（初设），不限制深度", RandomForestClassifier(random_state=SEED, n_jobs=-1), False),
    ("M5", "梯度提升树", "100 轮，学习率 0.1，深度 3", GradientBoostingClassifier(random_state=SEED), False),
    ("M6", "支持向量机", "RBF 核，C=1，gamma=scale", SVC(random_state=SEED), True),
    ("M7", "高斯朴素贝叶斯", "按特征独立高斯假设", GaussianNB(), True),
]


def main():
    train, valid, _ = load_split()
    num, bin_, cat = feature_cols()
    X_tr, y_tr = train[num + bin_ + cat], train[LABEL]
    X_va, y_va = valid[num + bin_ + cat], valid[LABEL]

    rows, pred_rows = [], []
    for code, name, setting, model, scale in MODELS:
        pipe = make_pipeline(model, num, bin_, cat, scale)
        pipe.fit(X_tr, y_tr)
        prob = get_scores(pipe, X_va)
        met = evaluate(y_va.values, prob)
        rows.append({"编号": code, "模型": name, "主要设置": setting, **met})
        for fn, lang, yt, yp, pp in zip(valid["full_name"], valid["language"], y_va, prob, (prob >= 0.5).astype(int)):
            pred_rows.append({"模型": name, "仓库": fn, "语言": lang, "真实标签": int(yt),
                              "预测概率": round(float(yp), 4), "预测标签": int(pp),
                              "是否正确": int(int(yt) == int(pp))})

    import pandas as pd
    res = pd.DataFrame(rows)
    save_csv(res.round(4), "model_comparison.csv")
    save_csv(pd.DataFrame(pred_rows), "valid_predictions_initial.csv")
    print(res[["编号", "模型", "准确率", "精确率", "召回率", "F1", "ROC_AUC", "PR_AUC"]].to_string(index=False))


if __name__ == "__main__":
    main()

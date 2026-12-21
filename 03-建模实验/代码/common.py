from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "input"
REPORTS = ROOT / "reports"
FIG = ROOT / "figures"
MODELS = ROOT / "models"

LABEL = "label_hot"
SEED = 42

NUM_COLS = ["age_days", "size_kb_log", "topics_count", "desc_len", "readme_words", "readme_has_badge"]
BIN_COLS = ["has_license", "has_wiki", "has_pages", "has_discussions", "readme_has_install",
            "readme_truncated", "readme_missing", "description_missing", "has_npm", "has_pypi"]
CAT_COLS = ["language", "owner_type"]
TEXT_COLS = ["readme_words", "readme_has_install", "readme_has_badge", "readme_truncated", "readme_missing"]

ALL_FEATURES = CAT_COLS + ["age_days", "size_kb", "has_license", "topics_count", "desc_len",
                           "has_wiki", "has_pages", "has_discussions"] + TEXT_COLS + ["description_missing", "has_npm", "has_pypi"]


def load_frame():
    df = pd.read_csv(DATA / "dataset.csv")
    df["size_kb_log"] = np.log1p(df["size_kb"])
    return df


def load_split():
    df = load_frame()
    return (df[df["split"] == "train"].reset_index(drop=True),
            df[df["split"] == "valid"].reset_index(drop=True),
            df[df["split"] == "test"].reset_index(drop=True))


def feature_cols(drop_text=False, drop_lang=False, drop_source=False):
    num = list(NUM_COLS)
    bin_ = list(BIN_COLS)
    cat = list(CAT_COLS)
    if drop_text:
        num = [c for c in num if c not in TEXT_COLS]
        bin_ = [c for c in bin_ if c not in TEXT_COLS]
    if drop_lang:
        cat = [c for c in cat if c != "language"]
    if drop_source:
        bin_ = [c for c in bin_ if c not in ("has_npm", "has_pypi")]
    return num, bin_, cat


def build_preprocessor(num, bin_, cat, scale=True):
    num_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale:
        num_steps.append(("scaler", StandardScaler()))
    parts = [("num", Pipeline(num_steps), num), ("bin", "passthrough", bin_)]
    if cat:
        parts.append(("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat))
    return ColumnTransformer(parts, remainder="drop")


def make_pipeline(model, num, bin_, cat, scale=True):
    return Pipeline([("prep", build_preprocessor(num, bin_, cat, scale)), ("model", model)])


def get_scores(pipe, X):
    if hasattr(pipe, "predict_proba"):
        return pipe.predict_proba(X)[:, 1]
    return pipe.decision_function(X)


def evaluate(y_true, y_prob, threshold=0.5):
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    out = {
        "准确率": accuracy_score(y_true, y_pred),
        "精确率": precision_score(y_true, y_pred, zero_division=0),
        "召回率": recall_score(y_true, y_pred, zero_division=0),
        "F1": f1_score(y_true, y_pred, zero_division=0),
        "ROC_AUC": roc_auc_score(y_true, y_prob) if len(set(y_true)) > 1 else np.nan,
        "PR_AUC": average_precision_score(y_true, y_prob) if len(set(y_true)) > 1 else np.nan,
        "TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn),
    }
    return out


def round_row(row, digits=4):
    return {k: (round(v, digits) if isinstance(v, float) else v) for k, v in row.items()}


def save_csv(df, name):
    REPORTS.mkdir(parents=True, exist_ok=True)
    df.to_csv(REPORTS / name, index=False, encoding="utf-8")
    print(f"写出 reports/{name}  {df.shape[0]} 行 {df.shape[1]} 列")


def save_json(obj, path):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"写出 {path.relative_to(ROOT)}")

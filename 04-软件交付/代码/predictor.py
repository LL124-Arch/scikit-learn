import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

LANGS = ["Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C++", "Jupyter Notebook"]
OWNER_TYPES = ["Organization", "User"]

NUM_FIELDS = ["age_days", "size_kb", "topics_count", "desc_len", "readme_words", "readme_has_badge"]
BIN_FIELDS = ["has_license", "has_wiki", "has_pages", "has_discussions", "readme_has_install",
              "readme_truncated", "readme_missing", "description_missing", "has_npm", "has_pypi"]
CAT_FIELDS = ["language", "owner_type"]
REQUIRED = CAT_FIELDS + NUM_FIELDS + BIN_FIELDS

FIELD_HELP = {
    "full_name": "仓库全名 owner/repo",
    "language": "主语言（8 个目标语言之一）",
    "owner_type": "账号类型 Organization / User",
    "age_days": "创建至今天数",
    "size_kb": "仓库体积（KB）",
    "topics_count": "话题标签数量",
    "desc_len": "简介字符数",
    "readme_words": "README 词数（缺失时留空）",
    "readme_has_badge": "README 徽章标记数量",
    "has_license": "是否声明许可证",
    "has_wiki": "是否开启 Wiki",
    "has_pages": "是否部署 Pages",
    "has_discussions": "是否开启 Discussions",
    "readme_has_install": "README 是否给出安装命令",
    "readme_truncated": "README 是否达到 4000 字符截断上限",
    "readme_missing": "README 是否缺失",
    "description_missing": "是否缺少简介",
    "has_npm": "npm 是否命中同名包",
    "has_pypi": "PyPI 是否命中同名包",
}


def base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def model_path():
    return base_dir() / "models" / "rf_hot_model.joblib"


def card_path():
    return base_dir() / "models" / "model_card.json"


def load_model():
    p = model_path()
    if not p.exists():
        raise FileNotFoundError(f"未找到模型文件：{p}")
    return joblib.load(p)


def validate_rows(rows):
    """rows: list[dict]。返回 (合法行列表, 错误信息列表)。"""
    errors, good = [], []
    for i, row in enumerate(rows, 1):
        name = row.get("full_name") or f"第 {i} 行"
        miss = [c for c in REQUIRED if c not in row or row[c] is None or str(row[c]).strip() == ""]
        miss = [c for c in miss if not (c == "readme_words" and str(row.get("readme_missing", "0")) == "1")]
        if miss:
            errors.append(f"{name}：缺少字段 {', '.join(miss)}")
            continue
        row_err = []
        if str(row["language"]).strip() not in LANGS:
            row_err.append(f"language「{row['language']}」不在 8 个目标语言内")
        if str(row["owner_type"]).strip() not in OWNER_TYPES:
            row_err.append(f"owner_type「{row['owner_type']}」应为 Organization 或 User")
        for c in NUM_FIELDS:
            v = str(row[c]).strip()
            if v == "" and c == "readme_words":
                continue
            try:
                fv = float(v)
                if fv < 0:
                    row_err.append(f"{c} 不能为负数")
            except ValueError:
                row_err.append(f"{c}「{v}」不是数值")
        for c in BIN_FIELDS:
            if str(row[c]).strip() not in ("0", "1", "0.0", "1.0"):
                row_err.append(f"{c}「{row[c]}」应为 0 或 1")
        if row_err:
            errors.append(f"{name}：" + "；".join(row_err))
        else:
            good.append(row)
    return good, errors


def to_frame(rows):
    df = pd.DataFrame(rows)
    for c in NUM_FIELDS + BIN_FIELDS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["size_kb_log"] = np.log1p(df["size_kb"])
    if "full_name" not in df.columns:
        df["full_name"] = [f"记录 {i}" for i in range(1, len(df) + 1)]
    return df


def predict(pipe, df, threshold=0.5):
    prob = pipe.predict_proba(df)[:, 1]
    out = df.copy()
    out["预测概率"] = np.round(prob, 4)
    out["判定"] = np.where(prob >= threshold, "热门", "非热门")
    return out


def feature_importance(pipe, top=12):
    prep = pipe.named_steps["prep"]
    rf = pipe.named_steps["model"]
    names = list(prep.get_feature_names_out())
    clean = []
    for n in names:
        n = n.split("__", 1)[-1]
        if n.startswith("language_"):
            n = "语言=" + n[len("language_"):]
        elif n.startswith("owner_type_"):
            n = "账号=" + n[len("owner_type_"):]
        elif n == "size_kb_log":
            n = "体积 log(KB)"
        clean.append(n)
    imp = rf.feature_importances_
    order = np.argsort(imp)[::-1][:top]
    return [(clean[i], float(imp[i])) for i in order]

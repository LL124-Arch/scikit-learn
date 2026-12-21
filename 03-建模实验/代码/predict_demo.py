import joblib
import numpy as np
import pandas as pd

from common import MODELS, DATA

pipe = joblib.load(MODELS / "rf_hot_model.joblib")
df = pd.read_csv(DATA / "dataset.csv")
df["size_kb_log"] = np.log1p(df["size_kb"])
demo = df[df["split"] == "test"].head(5)

prob = pipe.predict_proba(demo)[:, 1]
out = pd.DataFrame({"仓库": demo["full_name"].values, "语言": demo["language"].values,
                    "实际星标": demo["stargazers_count"].values,
                    "同语言 75 分位": demo["star_q75_by_lang"].values,
                    "热门概率": prob.round(3),
                    "判定": ["热门" if p >= 0.5 else "非热门" for p in prob]})
print(out.to_string(index=False))

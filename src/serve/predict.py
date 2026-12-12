"""Prediction for one lot and date with the A4 model, plus its top reasons.

Features come only from src.features.build_features (the A4 module). Reasons are
A4's linear SHAP: coefficient x (input - training average), summed back to each
feature; the training averages are in artifacts/explain_background.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.features import CATEGORICAL, FEATURES, build_features
from src.model import to_frame


def _source_feature(name: str) -> str:
    """Model input column name -> the FEATURES column it came from (same rule as A4)."""
    name = name.split("__", 1)[-1].removeprefix("missingindicator_")
    for c in CATEGORICAL:
        if name.startswith(c + "_"):
            return c
    return name


def _json_value(v):
    return None if isinstance(v, float) and math.isnan(v) else v


class Predictor:
    def __init__(self, artifacts: Path):
        artifacts = Path(artifacts)
        self.meta = json.loads((artifacts / "metadata.json").read_text(encoding="utf-8"))
        self.model = joblib.load(artifacts / "model.joblib")
        self.cut_off = float(self.meta["cut_off"])
        bg = json.loads((artifacts / "explain_background.json").read_text(encoding="utf-8"))
        self.names = list(self.model[:-1][-1].get_feature_names_out())
        if bg["names"] != self.names:
            raise ValueError("explain_background.json does not match the model's inputs")
        self.background = np.asarray(bg["means"], dtype=float)

    def frame(self, lot: dict, sale_date) -> pd.DataFrame:
        return to_frame([build_features(lot, sale_date)])

    def contributions(self, X: pd.DataFrame) -> tuple[pd.DataFrame, float]:
        prep, clf = self.model[:-1], self.model[-1]
        Z = prep.transform(X)
        Z = Z.toarray() if hasattr(Z, "toarray") else np.asarray(Z)
        coef = clf.coef_[0]
        parts = pd.DataFrame((Z - self.background) * coef, index=X.index,
                             columns=[_source_feature(n) for n in self.names])
        contrib = parts.T.groupby(level=0).sum().T.reindex(columns=FEATURES, fill_value=0.0)
        return contrib, float(clf.intercept_[0] + self.background @ coef)

    def predict(self, lot: dict, sale_date) -> dict:
        feats = build_features(lot, sale_date)
        X = to_frame([feats])
        p = float(self.model.predict_proba(X)[:, 1][0])
        contrib, _ = self.contributions(X)
        top = contrib.iloc[0].sort_values(key=abs, ascending=False).head(3)
        return {"features": {k: _json_value(v) for k, v in feats.items()},
                "probability": p, "above_median": int(p >= self.cut_off),
                "top_reasons": [{"feature": k, "value": _json_value(feats[k]), "log_odds": round(float(v), 4)}
                                for k, v in top.items()]}

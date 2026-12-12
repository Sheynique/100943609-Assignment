"""The A4 hand-off loads here and reproduces its own saved example (copied from the A3-A4 repo)."""
import json
from pathlib import Path

import joblib
import pandas as pd
import pytest

from src.features import FEATURES, build_features
from src.model import to_frame

ROOT = Path(__file__).resolve().parents[1]


def test_saved_model_reproduces_the_saved_example():
    meta = json.loads((ROOT / "artifacts" / "metadata.json").read_text(encoding="utf-8"))
    example = json.loads((ROOT / "artifacts" / "example.json").read_text(encoding="utf-8"))
    model = joblib.load(ROOT / "artifacts" / "model.joblib")
    feats = build_features(example["pluto_record"], example["sale_date"])
    assert meta["features"] == FEATURES == list(feats)
    for k, v in example["features"].items():
        assert (pd.isna(v) and pd.isna(feats[k])) or v == feats[k], k
    p = float(model.predict_proba(to_frame([feats]))[:, 1][0])
    assert p == pytest.approx(example["probability"], abs=1e-9)
    assert int(p >= meta["cut_off"]) == example["above_median"]

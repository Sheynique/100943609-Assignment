"""Feature parity, the most important test: the A4 saved example, sent through the
serving path (raw record -> import -> Parquet -> address lookup -> build_features),
gives exactly the features, probability and reasons the training pipeline saved."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import etl
from src.features import FEATURES, build_features
from src.serve.lookup import LotStore
from src.serve.predict import Predictor

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "artifacts" / "example.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def served(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("parity")
    record = {**EXAMPLE["pluto_record"], "borough": "QN"}
    raw = {c: record[c] for c in etl.RAW_COLUMNS}
    raw["bbl"], raw["zipcode"] = int(raw["bbl"]), int(raw["zipcode"])   # as PLUTO's CSV writes them
    pd.DataFrame([raw]).to_csv(tmp / "pluto.csv", index=False)
    etl.run_import(tmp / "pluto.csv", tmp)
    (lot,) = LotStore(tmp / "lots.parquet").find(EXAMPLE["address"])
    return lot


def test_serving_features_equal_training_features(served):
    feats = build_features(served, EXAMPLE["sale_date"])
    assert list(feats) == FEATURES
    for name, value in EXAMPLE["features"].items():
        assert feats[name] == value, name


def test_serving_prediction_and_reasons_equal_the_saved_example(served):
    out = Predictor(ROOT / "artifacts").predict(served, EXAMPLE["sale_date"])
    assert out["probability"] == pytest.approx(EXAMPLE["probability"], abs=1e-9)
    assert out["above_median"] == EXAMPLE["above_median"]
    assert {r["feature"]: r["log_odds"] for r in out["top_reasons"]} == EXAMPLE["top_reasons_log_odds"]


def test_reasons_add_up_to_the_models_log_odds(served):
    pred = Predictor(ROOT / "artifacts")
    X = pred.frame(served, "2025-03-10")
    contrib, base = pred.contributions(X)
    p = pred.model.predict_proba(X)[:, 1][0]
    assert contrib.sum(axis=1).iloc[0] + base == pytest.approx(np.log(p / (1 - p)), abs=1e-9)

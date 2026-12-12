"""The endpoint: the good request returns the acceptance response; each problem request returns its error."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src import etl
from src.serve.api import create_app

ROOT = Path(__file__).resolve().parents[1]
GOOD = {"address": "47-14 211 Street, Bayside, NY 11361", "sale_date": "2025-09-15"}


@pytest.fixture(scope="module")
def paths(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("api")
    etl.run_import(ROOT / "data" / "samples" / "lots_sample.csv", tmp)
    return tmp


@pytest.fixture(scope="module")
def client(paths):
    return TestClient(create_app(paths / "lots.parquet", ROOT / "artifacts", log_path=paths / "predictions.jsonl"))


def test_good_request_returns_the_acceptance_response(client):
    r = client.post("/predict", json=GOOD)
    assert r.status_code == 200
    assert r.json() == {
        "bbl": "4073270033",
        "matched_address": "47-14 211 STREET",
        "zipcode": "11361",
        "bldgclass": "A1",
        "sale_date": "2025-09-15",
        "probability": 0.5261,
        "above_median": 0,
        "cut_off": 0.57,
        "top_reasons": [
            {"feature": "bldgarea", "value": 1400.0, "log_odds": -0.3607},
            {"feature": "unitsres", "value": 1.0, "log_odds": -0.3013},
            {"feature": "sale_month", "value": 9, "log_odds": 0.1316},
        ],
        "features": {"lotarea": 3248.0, "bldgarea": 1400.0, "age": 85.0, "area_per_unit": 1400.0,
                     "unitsres": 1.0, "numfloors": 2.5, "bldgclass": "A1", "zipcode": "11361",
                     "far_used": 0.86, "sale_month": 9},
        "warning": "The model learned from January-June 2025 sales only; "
                   "for July-December dates its probability tends to run a few points high.",
        "model_version": "a4-01_logreg",
        "pluto_version": "24v2",
    }


def test_first_half_dates_have_no_warning(client):
    assert client.post("/predict", json={**GOOD, "sale_date": "2025-03-10"}).json()["warning"] is None


def test_address_not_found(client):
    r = client.post("/predict", json={**GOOD, "address": "1 Nowhere Street, NY 11361"})
    assert r.status_code == 404
    assert r.json() == {"error": "address_not_found",
                        "message": "No Queens lot matches '1 NOWHERE STREET' in ZIP 11361. Check the house "
                                   "number and street, e.g. '47-14 211 Street, Bayside, NY 11361'."}


def test_ambiguous_address_lists_the_candidates(client):
    r = client.post("/predict", json={**GOOD, "address": "101-18 102 Street"})
    assert r.status_code == 409
    assert r.json() == {
        "error": "ambiguous_address",
        "message": "2 Queens lots match '101-18 102 STREET'. Add the ZIP code to the address, "
                   "or send the bbl of the one you mean.",
        "candidates": [
            {"bbl": "4019390001", "address": "101-18 102 STREET", "zipcode": "11368", "bldgclass": "C0"},
            {"bbl": "4094190001", "address": "101-18 102 STREET", "zipcode": "11416", "bldgclass": "B2"},
        ]}


def test_ambiguous_address_is_resolved_by_zip_or_bbl(client):
    assert client.post("/predict", json={**GOOD, "address": "101-18 102 Street, NY 11416"}).json()["bbl"] == "4094190001"
    r = client.post("/predict", json={**GOOD, "address": "10-31 McBride St, NY 11691", "bbl": 4157140002})
    assert r.status_code == 200 and r.json()["bbl"] == "4157140002"


@pytest.mark.parametrize("bad_date", ["2025-02-30", "15/09/2025", "2024-12-31", "2026-01-01", "soon"])
def test_invalid_date(client, bad_date):
    r = client.post("/predict", json={**GOOD, "sale_date": bad_date})
    assert r.status_code == 422
    assert r.json() == {"error": "invalid_date",
                        "message": f"sale_date must be a real date written YYYY-MM-DD, from 2025-01-01 "
                                   f"to 2025-12-31 (got '{bad_date}')."}


def test_out_of_scope_lot(client):
    r = client.post("/predict", json={**GOOD, "address": "209-10 41 Avenue, Bayside, NY 11361"})
    assert r.status_code == 422
    assert r.json() == {"error": "out_of_scope",
                        "message": "BBL 4062160001 (209-10 41 AVENUE, 11361): not a 1-3 family house "
                                   "(PLUTO class D4). The model only covers 1-3 family houses in Queens."}


def test_missing_field_is_a_clear_422(client):
    r = client.post("/predict", json={"sale_date": "2025-09-15"})
    assert r.status_code == 422
    assert r.json() == {"error": "invalid_request", "message": "address: Field required"}


def test_each_prediction_is_logged(client, paths):
    client.post("/predict", json=GOOD)
    last = json.loads((paths / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert last["bbl"] == "4073270033" and last["features"]["zipcode"] == "11361"


def test_without_imported_data_predict_says_what_to_do(tmp_path):
    c = TestClient(create_app(tmp_path / "missing.parquet", ROOT / "artifacts", log_path=None))
    assert c.get("/health").json() == {"status": "not_ready", "model_version": "a4-01_logreg", "pluto_version": "24v2", "lots": 0}
    r = c.post("/predict", json=GOOD)
    assert r.status_code == 503 and r.json()["error"] == "not_ready"


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "model_version": "a4-01_logreg", "pluto_version": "24v2", "lots": 8}


def test_the_a2_app_keeps_its_add_route_and_gains_predict():
    from Main import app
    c = TestClient(app)
    assert c.get("/add", params={"a": 2, "b": 3}).json() == {"sum": 5}
    assert "/predict" in {r.path for r in app.routes}

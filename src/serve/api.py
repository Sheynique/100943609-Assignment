"""FastAPI routes for /predict and /health. Main.py (the A2 app) builds its app here.

Request: address + proposed sale date (+ optional bbl), validated by Pydantic.
Path: address -> lot (imported data only) -> in_scope -> build_features (A4 module)
-> A4 model -> probability, class, reasons, and the versions to trace it.
Errors never crash the app: each gets a status code and {"error", "message"}.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from src.address import parse_address
from src.features import in_scope
from src.serve.lookup import LotStore
from src.serve.predict import Predictor

ROOT = Path(__file__).resolve().parents[2]
FIRST_DAY, LAST_DAY = dt.date(2025, 1, 1), dt.date(2025, 12, 31)
EXAMPLE_ADDRESS = "47-14 211 Street, Bayside, NY 11361"
MONTH_WARNING = ("The model learned from January-June 2025 sales only; "
                 "for July-December dates its probability tends to run a few points high.")


class PredictRequest(BaseModel):
    address: str = Field(min_length=3, max_length=200, examples=[EXAMPLE_ADDRESS])
    sale_date: dt.date = Field(examples=["2025-09-15"])
    bbl: int | None = Field(default=None, description="Only needed when the address matches several lots.")

    @field_validator("sale_date")
    @classmethod
    def in_2025(cls, v: dt.date) -> dt.date:
        if not FIRST_DAY <= v <= LAST_DAY:
            raise ValueError("outside 2025")
        return v


class ServeError(Exception):
    def __init__(self, status: int, error: str, message: str, **extra):
        self.status, self.body = status, {"error": error, "message": message, **extra}


def _lot_label(lot: dict) -> str:
    return f"BBL {lot['bbl']} ({lot['address']}, {lot['zipcode']})"


def create_app(lots_path: Path | None = None, artifacts: Path | None = None,
               log_path: Path | None = ROOT / "logs" / "predictions.jsonl") -> FastAPI:
    lots_path = Path(lots_path or os.environ.get("LOTS_PATH", ROOT / "data" / "clean" / "lots.parquet"))
    predictor = Predictor(Path(artifacts or os.environ.get("ARTIFACTS_DIR", ROOT / "artifacts")))
    store = LotStore(lots_path) if lots_path.exists() else None
    versions = {"model_version": predictor.meta["model_version"], "pluto_version": predictor.meta["pluto_version"]}

    app = FastAPI(title="Queens above-median sale model",
                  description="Assignment 2 app, extended in Assignment 5 with /predict (A4 model).")

    @app.exception_handler(ServeError)
    async def serve_error(_: Request, exc: ServeError):
        return JSONResponse(exc.body, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def bad_request(_: Request, exc: RequestValidationError):
        errors = exc.errors()
        for e in errors:
            if "sale_date" in e["loc"]:
                return JSONResponse({"error": "invalid_date", "message":
                                     f"sale_date must be a real date written YYYY-MM-DD, from {FIRST_DAY} "
                                     f"to {LAST_DAY} (got '{e.get('input')}')."}, status_code=422)
        e = errors[0]
        field = ".".join(str(p) for p in e["loc"] if p != "body")
        return JSONResponse({"error": "invalid_request", "message": f"{field}: {e['msg']}"}, status_code=422)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok" if store else "not_ready", **versions, "lots": len(store.lots) if store else 0}

    @app.post("/predict")
    def predict(req: PredictRequest) -> dict:
        if store is None:
            raise ServeError(503, "not_ready", "No imported lot data. Run the import first: python -m src.etl")
        lots = store.find(req.address, bbl=req.bbl)
        if not lots:
            key, zipcode = parse_address(req.address)
            where = f" in ZIP {zipcode}" if zipcode else ""
            where += f" with BBL {req.bbl}" if req.bbl is not None else ""
            raise ServeError(404, "address_not_found",
                             f"No Queens lot matches '{key}'{where}. Check the house number and street, "
                             f"e.g. '{EXAMPLE_ADDRESS}'.")
        if len(lots) > 1:
            raise ServeError(409, "ambiguous_address",
                             f"{len(lots)} Queens lots match '{lots[0]['address_key']}'. Add the ZIP code to the "
                             f"address, or send the bbl of the one you mean.",
                             candidates=[{"bbl": str(l["bbl"]), "address": l["address"], "zipcode": l["zipcode"],
                                          "bldgclass": l["bldgclass"]} for l in lots])
        lot = lots[0]
        ok, why = in_scope(lot)
        if not ok:
            raise ServeError(422, "out_of_scope", f"{_lot_label(lot)}: {why}. "
                                                  f"The model only covers 1-3 family houses in Queens.")
        out = predictor.predict(lot, req.sale_date)
        response = {"bbl": str(lot["bbl"]), "matched_address": lot["address"], "zipcode": lot["zipcode"],
                    "bldgclass": lot["bldgclass"], "sale_date": req.sale_date.isoformat(),
                    "probability": round(out["probability"], 4), "above_median": out["above_median"],
                    "cut_off": predictor.cut_off, "top_reasons": out["top_reasons"], "features": out["features"],
                    "warning": MONTH_WARNING if req.sale_date.month > 6 else None, **versions}
        if log_path:
            Path(log_path).parent.mkdir(parents=True, exist_ok=True)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"time": dt.datetime.now().isoformat(timespec="seconds"), **{
                    k: response[k] for k in ("bbl", "sale_date", "features", "probability", "above_median",
                                             "model_version")}}) + "\n")
        return response

    return app

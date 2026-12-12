"""Save the A4 training averages of the model's inputs, for the reasons in /predict.

    python tools/make_background.py --labelled ../100943609/data/processed/labelled.csv

Reads the A4 labelled table (built by `python -m src.dataset` in the A3-A4 repo),
keeps the development rows (Jan-Jun 2025, the model's training rows), passes them
through the saved model's preprocessing and writes the column averages to
artifacts/explain_background.json. The model itself is not touched or refitted.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.model import to_frame  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labelled", type=Path, required=True)
    a = ap.parse_args()
    dev = pd.read_csv(a.labelled, dtype={"zipcode": str})
    dev = dev[dev["split"] == "development"]
    model = joblib.load(ROOT / "artifacts" / "model.joblib")
    Z = model[:-1].transform(to_frame(dev))
    Z = Z.toarray() if hasattr(Z, "toarray") else np.asarray(Z)
    out = {"source": "A4 labelled table, development rows (2025-01-01 to 2025-06-30)", "rows": int(len(dev)),
           "names": list(model[:-1][-1].get_feature_names_out()), "means": [float(x) for x in Z.mean(axis=0)]}
    (ROOT / "artifacts" / "explain_background.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"saved averages of {len(out['names'])} model inputs over {len(dev)} development rows")


if __name__ == "__main__":
    main()

from fastapi import FastAPI

from src.serve.api import create_app

# Assignment 2 app, extended in Assignment 5: create_app adds /health and /predict
# (the A4 model served on imported PLUTO data). The original /add route is kept.
app: FastAPI = create_app()


@app.get("/add")
def add_numbers(a: int, b: int) -> dict[str, int]:
    return {"sum": a + b}

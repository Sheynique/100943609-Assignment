# Serves POST /predict (A2 app + A5). Model and imported data are COPIED in, so
# `docker build` + `docker run` work on any machine with no folders to mount.
# Build after the import:  python -m src.etl  ->  data/clean/lots.parquet
FROM python:3.14-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Exact package versions the A4 model was saved with (see requirements.txt).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY Main.py .
COPY src/ src/
COPY artifacts/ artifacts/
COPY data/clean/lots.parquet data/clean/lots.parquet
# Tests and their made-up samples, so the container can test itself.
COPY tests/ tests/
COPY data/samples/ data/samples/

EXPOSE 8000
CMD ["uvicorn", "Main:app", "--host", "0.0.0.0", "--port", "8000"]

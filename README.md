# Used Car Price Precision — FastAPI Backend

REST API and SQLite persistence service for **Used Car Price Precision**, powered by the trained ML package in [`used-car-price-precision-ml`](https://github.com/zubedazainab622-byte/used-car-price-precision-ml).

## Endpoints

- `GET /api/health`
- `GET /api/catalog`
- `POST /api/predict`
- `GET /api/models`
- `GET /api/analytics`
- `GET /api/history`
- `DELETE /api/history/{id}`

## Local Run

```bash
pip install -r requirements.txt
uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

## Cloud Hosting Note

Because the ML inference stack (`scikit-learn`, `scipy`, `xgboost`, `pandas`, `numpy`) exceeds Vercel's 250 MB uncompressed serverless bundle limit, this service includes a `Dockerfile` and `render.yaml` for instant deployment on Render, Railway, or Fly.io. CORS is preconfigured for `https://*.vercel.app` origins.

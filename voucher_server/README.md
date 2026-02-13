# Voucher Backend (FastAPI)

## Local run
```bash
cd voucher_server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export VOUCHER_API_KEY="your-secret-key"
export DATABASE_URL="postgresql://user:pass@host:5432/dbname"
export CLOUDINARY_CLOUD_NAME="your-cloud-name"
export CLOUDINARY_API_KEY="your-api-key"
export CLOUDINARY_API_SECRET="your-api-secret"

uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Health check:
```bash
curl http://localhost:8000/health
```

API uses header `X-API-Key` for all protected endpoints.

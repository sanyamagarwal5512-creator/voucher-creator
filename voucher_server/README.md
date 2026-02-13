# Voucher Backend (FastAPI)

## Local run
```bash
cd voucher_server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export VOUCHER_API_KEY="your-secret-key"
export VOUCHER_DATA_DIR="$(pwd)/data"

uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Health check:
```bash
curl http://localhost:8000/health
```

API uses header `X-API-Key` for all protected endpoints.

# Precision Alpha AI Backend V1

Backend foundation for Precision Alpha AI.

## Demo Login
Email: master
Password: alpha2026

## What this includes
- FastAPI backend
- SQLite database
- Auth token login
- Signal scanner endpoint
- Risk Lock settings
- Paper trade creation and closing
- Performance tracking
- Broker-ready placeholder
- Real execution blocked for safety

## Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
http://127.0.0.1:8000

API docs:
http://127.0.0.1:8000/docs

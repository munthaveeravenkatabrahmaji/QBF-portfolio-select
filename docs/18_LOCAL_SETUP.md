# QBF Intelligence Platform — Local Setup Guide (Windows / Linux)

## 🚀 Step-by-Step Setup

### 1. Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL 14+ (Optional; automatically falls back to local SQLite database `qbf_platform.db` if PostgreSQL service is not active)

### 2. Backend Setup
```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env

# Train ML Models
python ..\ml\training\train_difficulty_model.py

# Seed Admin & Solvers
python ..\scripts\seed_database.py

# Start Backend Server
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```

### 4. Running Unit Tests
```powershell
backend\venv\Scripts\python.exe -m pytest tests/
```

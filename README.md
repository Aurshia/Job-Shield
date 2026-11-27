# JobShield

Offline AI-powered suspicious job advertisement screening (research prototype).

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
cd frontend
npm install
cd ..
```

## Run backend (terminal 1)
.\.venv\Scripts\Activate.ps1
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000

## Run frontend (terminal 2)

```powershell
cd frontend
npm run dev -- --host 127.0.0.1
```

Open http://127.0.0.1:5173

## Tests
cd backend
python -m pytest## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
cd frontend
npm install
cd ..
```

## Run backend (terminal 1)

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Run frontend (terminal 2)

```powershell
cd frontend
npm run dev -- --host 127.0.0.1
```
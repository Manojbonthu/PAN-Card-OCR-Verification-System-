# PAN Card Verification System

## Folder Structure
```
pan_verify/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── ocr_engine.py
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   └── register.html
└── README.md
```

## Setup Steps

### 1. PostgreSQL — Create the database
```sql
CREATE DATABASE pan_verify_db;
```
Update `backend/database.py` with your PostgreSQL username and password.

### 2. Python virtual environment (use Python 3.11 for PaddleOCR compatibility)
```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
cd backend
pip install -r requirements.txt
```

### 3. Run the backend
```powershell

1---    cd backend 
2---    & "c:\Users\HP\OneDrive\Documents\AI project\pan_verify\venv\Scripts\Activate.ps1"
3---    $env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK = "True"
4--     uvicorn main:app --reload --port 8000
```

### 4. Open the frontend
Just open `frontend/index.html` in your browser (double-click or use Live Server in VS Code).

## How it works
1. User uploads PAN card image → PaddleOCR extracts First Name, Last Name, DOB, PAN Number
2. Extracted details are stored in PostgreSQL and shown on screen
3. User clicks "Continue to Registration" → goes to register.html
4. User manually types First Name, Last Name, DOB
5. Backend compares entered values with stored PAN scan record
6. Shows ✅ Registration Successful or ❌ with which fields don't match

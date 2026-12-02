# Invoice Processor — ASA Case Study (PS-1)

AI-powered invoice processing pipeline. Upload a vendor invoice PDF → AI extracts fields → matches to PO → runs business rules → returns Approved / Flagged / Rejected with reasoning.

## Local Setup

### Backend
```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
# edit .env → set VITE_API_URL=http://localhost:8000
npm run dev
```

## Deploy

### Backend → Railway
1. Create new Railway project → New Service → GitHub repo
2. Set root directory to `backend/`
3. Add env vars: `GEMINI_API_KEY`, `DATABASE_URL` (Railway Postgres or leave SQLite)
4. Railway auto-detects `nixpacks.toml` — Tesseract and Poppler are installed automatically

### Frontend → Vercel / Netlify
1. Connect repo → set base dir to `frontend/`
2. Build command: `npm run build`, output: `dist`
3. Add env var: `VITE_API_URL=https://your-railway-backend.up.railway.app`

## Edge Cases
| ID | Scenario | Behavior |
|----|----------|----------|
| EC-1 | Scanned image PDF | OCR fallback via Tesseract |
| EC-2 | Duplicate invoice number | Rejected — duplicate detected |
| EC-3 | Amount >2% over PO tolerance | Flagged for review |
| EC-4 | PO fully consumed | Rejected — no remaining budget |

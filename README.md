# 🛒 Grocery AI Order Planner

Production-ready full-stack app that:

1. Ingests grocery order history from **Amazon, Blinkit, BigBasket** (CSV) and **Reliance Retail** (PDF bills, OCR-friendly).
2. Normalizes raw product names into canonical products via **RapidFuzz + sentence-transformers embeddings**.
3. Predicts a **monthly grocery plan** using cadence + long-run rate, with confidence scores.
4. Scrapes **Amazon Fresh / Blinkit / BigBasket** with Playwright, fuzzy-matches titles, normalizes pack sizes, and picks the best per-unit price.
5. Sends a **WhatsApp summary** with product links via Twilio.

---

## 📁 Folder structure

```
grocery-ai-planner/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── auth.py
│   │   ├── routers/      # auth, upload, parse, products, predict, deals, whatsapp
│   │   ├── services/     # csv_parser, pdf_parser, normalizer, predictor, price_compare, whatsapp_service
│   │   └── scrapers/     # base, amazon, blinkit, bigbasket
│   ├── requirements.txt
│   ├── schema.sql
│   └── .env.example
├── frontend/
│   ├── app/              # / · /login · /dashboard · /upload · /predictions · /deals
│   ├── components/Navbar.tsx
│   ├── lib/api.ts
│   ├── package.json
│   ├── tailwind.config.js
│   └── next.config.js
└── README.md
```

---

## 🧱 Tech stack

| Layer        | Choice |
| ------------ | ------ |
| Frontend     | Next.js 14 (App Router) + Tailwind |
| Backend      | FastAPI + SQLAlchemy 2 |
| DB           | PostgreSQL |
| AI matching  | RapidFuzz + `sentence-transformers/all-MiniLM-L6-v2` |
| PDF / OCR    | pdfplumber + pytesseract |
| Scraping     | Playwright (Chromium) |
| WhatsApp     | Twilio |

---

## 🔌 API endpoints

| Method | Path             | Body / Query | Returns |
| ------ | ---------------- | ------------ | ------- |
| POST   | `/auth/register` | `{email, password, full_name?, phone?}` | JWT |
| POST   | `/auth/login`    | form (`username`, `password`) | JWT |
| GET    | `/auth/me`       | — | current user |
| POST   | `/upload`        | multipart `source` + `file` (.csv / .pdf) | rows ingested |
| POST   | `/parse`         | — | products normalized |
| GET    | `/products`      | — | list of normalized products |
| POST   | `/predict`       | `{month?: YYYY-MM-DD}` | monthly predictions |
| POST   | `/find-deals`    | `{canonical_names?, platforms?}` | live deals |
| POST   | `/send-whatsapp` | `{to_number?, only_best_price?, canonical_names?}` | Twilio sid |

All endpoints except `/auth/*` require `Authorization: Bearer <jwt>`.

---

## ⚙️ Setup — backend

### 1. PostgreSQL

```bash
createdb grocery_planner
psql -U postgres -d grocery_planner -f backend/schema.sql
```

### 2. Python env + deps

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
playwright install chromium
```

### 3. Environment

```bash
cp .env.example .env
# edit DATABASE_URL, SECRET_KEY, TWILIO_*, TESSERACT_CMD
```

For OCR on Reliance scanned bills install **Tesseract** (Windows installer:
[github.com/UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki)) and point `TESSERACT_CMD` at it.

### 4. Run

```bash
uvicorn app.main:app --reload --port 8000
```

Swagger UI: http://localhost:8000/docs

---

## ⚙️ Setup — frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # adjust NEXT_PUBLIC_API_URL if needed
npm run dev
```

Open http://localhost:3000.

---

## 🧠 How it works

### Normalization (`services/normalizer.py`)

1. Strip pack sizes / units / stop-words from each raw title.
2. Cluster with RapidFuzz `token_set_ratio` (threshold 82).
3. Re-merge clusters whose canonical names embed close (cosine ≥ 0.72) using
   `all-MiniLM-L6-v2` — catches "atta" ↔ "whole wheat flour".
4. For each cluster compute `avg_quantity`, `purchase_count`, `avg_interval_days`.

### Prediction (`services/predictor.py`)

```
predicted_qty = 0.6 * (days_in_month / avg_interval) * avg_pack_size
              + 0.4 * (total_qty_ever / months_observed)
```

Confidence blends purchase count saturation with interval stability (1 − CV).

### Price comparison (`services/price_compare.py`)

* Run all platform scrapers in parallel.
* RapidFuzz token-set match against the canonical name (≥ 0.55).
* Convert pack to a base unit (kg / l / pcs).
* Pick the lowest unit price per product across platforms → `is_best_price`.

### WhatsApp (`services/whatsapp_service.py`)

Builds a Markdown-style summary grouped by product, marks the BEST line, and sends via Twilio. Without Twilio creds the message is logged as a `dry_run` so you can develop offline.

---

## 🔐 Env reference

| Var                            | Used by      |
| ------------------------------ | ------------ |
| `DATABASE_URL`                 | SQLAlchemy   |
| `SECRET_KEY`, `ALGORITHM`      | JWT          |
| `ACCESS_TOKEN_EXPIRE_MINUTES`  | JWT TTL      |
| `TWILIO_ACCOUNT_SID`           | Twilio       |
| `TWILIO_AUTH_TOKEN`            | Twilio       |
| `TWILIO_WHATSAPP_FROM`         | Sandbox `whatsapp:+14155238886` works for testing |
| `UPLOAD_DIR`                   | upload destination |
| `TESSERACT_CMD`                | absolute path on Windows |
| `SCRAPER_HEADLESS`             | `false` if you want to debug a scraper visually |

---

## 🧪 Quick smoke test

```bash
# 1. Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"a@b.com","password":"secret123","phone":"+919812345678"}'

# 2. Upload (token from step 1)
curl -X POST http://localhost:8000/upload \
  -H "Authorization: Bearer <TOKEN>" \
  -F source=amazon -F file=@amazon_orders.csv

# 3. Parse → Predict → Deals → WhatsApp
curl -X POST http://localhost:8000/parse        -H "Authorization: Bearer <TOKEN>"
curl -X POST http://localhost:8000/predict      -H "Authorization: Bearer <TOKEN>" -d '{}'
curl -X POST http://localhost:8000/find-deals   -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" -d '{}'
curl -X POST http://localhost:8000/send-whatsapp -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" -d '{"only_best_price":true}'
```

---

## ⚠️ Notes on scraping

E-commerce sites change layouts often — selectors in `app/scrapers/*.py` are best-effort and will need periodic maintenance. Scrapers fail silently (return `[]`) so the rest of the pipeline keeps working. For Blinkit, set `SCRAPER_HEADLESS=false` once and accept the location prompt to seed cookies if results come back empty.

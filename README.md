# LoanCheck — Loan Eligibility & Affordability Checker

A full-stack loan eligibility checker that calculates a debt-to-income ratio, runs an approval decision against configurable thresholds, and stores every application permanently in a SQLite database via a REST API backend.

![Status](https://img.shields.io/badge/status-live-success)
![Phase](https://img.shields.io/badge/stack-full--stack-blue)

---

## Overview

LoanCheck mirrors the kind of decision engine used inside real lending products at banks like Capitec and African Bank. A user submits their monthly income, existing debt repayments, and requested loan amount. The system calculates their debt-to-income ratio, compares it against approval thresholds, and returns an Approved, Conditional, or Declined decision with a written reason. Every application is stored in a SQLite database and displayed in a live history panel.

This project was built to demonstrate full-stack development — a JavaScript frontend talking to a Python Flask REST API, backed by a real database.

---

## Features

- **Debt-to-income decision engine** — approved below 30%, conditional between 30–43%, declined above 43%
- **Live affordability preview** — DTI bar updates in real time as the user types, before submitting
- **Three decline rules** — minimum income threshold, maximum loan-to-income ratio, and DTI ceiling
- **Written decision reason** — every result explains exactly why it was approved or declined
- **Persistent database storage** — every application saved to SQLite via REST API
- **Application history panel** — last 8 applications shown with decision badge
- **Live stats counter** — approved, declined, and total counts update after every submission
- **Clear history** — wipes all records from the database with a confirmation prompt
- **Standard repayment formula** — uses the real reducing-balance loan formula (18% per annum)

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Structure | HTML5 | Page layout and content |
| Styling | CSS3 | Light banking theme, responsive grid |
| Logic | JavaScript (vanilla) | Form handling, live preview, API calls |
| Backend | Python + Flask | REST API, decision engine, request handling |
| Database | SQLite | Permanent storage of all applications |
| Deployment | Render | Live hosted backend |

---

## Project Structure

```
LoanCheck/
├── backend/
│   ├── app.py            # Flask server — API routes and decision engine
│   ├── requirements.txt  # Python dependencies
│   ├── test_api.py       # Decision engine unit tests
│   ├── Procfile          # Render deployment start command
│   └── .gitignore        # Excludes database file and cache
└── frontend/
    ├── index.html        # Page structure
    ├── style.css         # All styling
    └── script.js         # API calls, live preview, UI updates
```

---

## How the Decision Engine Works

Every application runs through four checks in order:

1. **Minimum income** — income below R3 000/month is declined immediately
2. **Maximum loan size** — loan amount above 36× monthly income is declined
3. **DTI ceiling** — debt-to-income ratio above 43% is declined
4. **DTI caution zone** — DTI between 30–43% returns a Conditional result
5. **DTI safe zone** — DTI below 30% is Approved

The monthly repayment is calculated using the standard reducing-balance formula:

```
repayment = principal × (r × (1 + r)^n) / ((1 + r)^n - 1)
```

Where `r` = monthly interest rate (1.5%) and `n` = term in months.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/apply` | Submit application, get decision back |
| GET | `/api/applications` | Fetch all stored applications |
| DELETE | `/api/applications` | Clear all application records |
| GET | `/api/stats` | Get approved / declined / total counts |

---

## How to Run Locally

**1. Clone the repository**
```
git clone https://github.com/lekgothecodes/loan-eligibility-checker.git
cd loan-eligibility-checker
```

**2. Install dependencies**
```
cd backend
pip install -r requirements.txt
```

**3. Start the server**
```
python app.py
```

**4. Open in browser**
```
http://localhost:5000
```

No separate frontend server needed — Flask serves both the API and the frontend files.

---

## Running the Tests

```
cd backend
python test_api.py
```

Expected output:
```
✓ PASS  Income:R25000  Debt:R2000  Loan:R50000  → Approved
✓ PASS  Income:R25000  Debt:R8000  Loan:R80000  → Declined
✓ PASS  Income:R2500   Debt:R0     Loan:R10000  → Declined
✓ PASS  Income:R15000  Debt:R3500  Loan:R30000  → Conditional

All tests passed.
```

---

## Roadmap

- [x] **Phase 1** — Frontend decision preview (live DTI bar, form validation)
- [x] **Phase 2** — Flask REST API backend with SQLite storage
- [x] **Phase 3** — Deployed to Render (live backend)
- [ ] **Phase 4** — User authentication (login / register)
- [ ] **Phase 5** — MySQL migration for multi-user production database
- [ ] **Phase 6** — PDF application report generation

---

## Why This Project

Built to demonstrate practical full-stack engineering in a banking and lending domain — the same problem space tackled by companies like BBD across their financial services clients. The decision engine is based on real debt-to-income thresholds used by South African lenders, not arbitrary mock logic.

---

## Author

**Lekgothe**
Final-year Computer Engineering student, Cape Peninsula University of Technology (CPUT)
github.com/lekgothecodes

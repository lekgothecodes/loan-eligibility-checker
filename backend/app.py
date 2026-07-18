"""
LoanCheck — Backend API
Flask + SQLite
Serves the frontend files AND the API from one server.
Run: python app.py
Then open: http://localhost:5000
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime

# tell Flask where the frontend folder is
FRONTEND = os.path.join(os.path.dirname(__file__), '..', 'frontend')

app = Flask(__name__, static_folder=FRONTEND, static_url_path='')
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), 'loancheck.db')

MONTHLY_RATE = 0.015
DTI_SAFE     = 0.30
DTI_CAUTION  = 0.43


# ── DATABASE ───────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT    NOT NULL,
            income        REAL    NOT NULL,
            existing_debt REAL    NOT NULL,
            loan_amount   REAL    NOT NULL,
            term_months   INTEGER NOT NULL,
            purpose       TEXT    NOT NULL,
            repayment     REAL    NOT NULL,
            total_debt    REAL    NOT NULL,
            dti_percent   INTEGER NOT NULL,
            decision      TEXT    NOT NULL,
            reason        TEXT    NOT NULL,
            created_at    TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# ── DECISION ENGINE ────────────────────────────────────
def calc_repayment(principal, term_months):
    r = MONTHLY_RATE
    return round(principal * (r * (1 + r) ** term_months) / ((1 + r) ** term_months - 1), 2)

def make_decision(income, existing_debt, loan_amount, term_months):
    repayment   = calc_repayment(loan_amount, term_months)
    total_debt  = existing_debt + repayment
    dti         = total_debt / income if income > 0 else 1
    dti_percent = round(dti * 100)

    if income < 3000:
        decision = "Declined"
        reason   = (f"Minimum qualifying income is R3 000/month. "
                    f"Applicant income of R{income:,.2f} does not meet this threshold.")
    elif loan_amount > income * 36:
        decision = "Declined"
        reason   = (f"Requested loan of R{loan_amount:,.2f} exceeds 36× monthly income "
                    f"(maximum R{income * 36:,.2f}).")
    elif dti > DTI_CAUTION:
        decision = "Declined"
        reason   = (f"Debt-to-income ratio of {dti_percent}% exceeds the 43% maximum. "
                    f"Total monthly debt of R{total_debt:,.2f} is too high against "
                    f"income of R{income:,.2f}.")
    elif dti > DTI_SAFE:
        decision = "Conditional"
        reason   = (f"Debt-to-income ratio of {dti_percent}% is in the caution zone (30–43%). "
                    f"Monthly repayment would be R{repayment:,.2f}.")
    else:
        decision = "Approved"
        reason   = (f"Debt-to-income ratio of {dti_percent}% is within the safe zone. "
                    f"Monthly repayment of R{repayment:,.2f} is affordable against "
                    f"income of R{income:,.2f}.")

    return {
        "decision":    decision,
        "reason":      reason,
        "repayment":   repayment,
        "total_debt":  total_debt,
        "dti_percent": dti_percent
    }


# ── SERVE FRONTEND ─────────────────────────────────────
@app.route('/')
def serve_frontend():
    """Serve index.html when someone visits http://localhost:5000"""
    return send_from_directory(FRONTEND, 'index.html')


# ── API ROUTES ─────────────────────────────────────────
@app.route("/api/apply", methods=["POST"])
def apply():
    data = request.get_json()

    required = ["name", "income", "loanAmount", "termMonths", "purpose"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    name          = str(data["name"]).strip()
    income        = float(data["income"])
    existing_debt = float(data.get("existingDebt", 0))
    loan_amount   = float(data["loanAmount"])
    term_months   = int(data["termMonths"])
    purpose       = str(data["purpose"])

    if not name:
        return jsonify({"error": "Name is required"}), 400
    if income <= 0 or loan_amount <= 0:
        return jsonify({"error": "Income and loan amount must be positive"}), 400

    result = make_decision(income, existing_debt, loan_amount, term_months)

    conn = get_db()
    conn.execute("""
        INSERT INTO applications
          (name, income, existing_debt, loan_amount, term_months, purpose,
           repayment, total_debt, dti_percent, decision, reason, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name, income, existing_debt, loan_amount, term_months, purpose,
        result["repayment"], result["total_debt"], result["dti_percent"],
        result["decision"], result["reason"],
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    conn.commit()
    conn.close()

    return jsonify({
        "name":       name,
        "loanAmount": loan_amount,
        "termMonths": term_months,
        "purpose":    purpose,
        "repayment":  result["repayment"],
        "totalDebt":  result["total_debt"],
        "dtiPercent": result["dti_percent"],
        "decision":   result["decision"],
        "reason":     result["reason"]
    }), 201


@app.route("/api/applications", methods=["GET"])
def get_applications():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM applications ORDER BY id DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


@app.route("/api/applications", methods=["DELETE"])
def delete_applications():
    conn = get_db()
    conn.execute("DELETE FROM applications")
    conn.commit()
    conn.close()
    return jsonify({"message": "All applications cleared"}), 200


@app.route("/api/stats", methods=["GET"])
def get_stats():
    conn = get_db()
    rows = conn.execute("""
        SELECT decision, COUNT(*) as count
        FROM applications
        GROUP BY decision
    """).fetchall()
    conn.close()
    stats = {"Approved": 0, "Declined": 0, "Conditional": 0, "total": 0}
    for row in rows:
        stats[row["decision"]] = row["count"]
        stats["total"] += row["count"]
    return jsonify(stats)


# ── START ──────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    print("\n  LoanCheck is running.")
    print("  Open your browser and go to: http://localhost:5000\n")
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)

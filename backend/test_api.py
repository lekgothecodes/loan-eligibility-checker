"""
Quick test — run this to verify the decision engine works
without needing the full Flask server running.
python test_api.py
"""

MONTHLY_RATE = 0.015
DTI_SAFE     = 0.30
DTI_CAUTION  = 0.43

def calc_repayment(principal, term_months):
    r = MONTHLY_RATE
    return round(principal * (r * (1 + r) ** term_months) / ((1 + r) ** term_months - 1), 2)

def make_decision(income, existing_debt, loan_amount, term_months):
    repayment  = calc_repayment(loan_amount, term_months)
    total_debt = existing_debt + repayment
    dti        = total_debt / income
    dti_pct    = round(dti * 100)

    if income < 3000:
        return "Declined", f"Income R{income} below R3000 minimum", dti_pct
    elif loan_amount > income * 36:
        return "Declined", f"Loan exceeds 36x income limit", dti_pct
    elif dti > DTI_CAUTION:
        return "Declined", f"DTI {dti_pct}% exceeds 43% maximum", dti_pct
    elif dti > DTI_SAFE:
        return "Conditional", f"DTI {dti_pct}% in caution zone (30-43%)", dti_pct
    else:
        return "Approved", f"DTI {dti_pct}% within safe zone", dti_pct

# ── TEST CASES ─────────────────────────────────────────
tests = [
    # (income, debt, loan,  term, expected)
    (25000, 2000, 50000, 24,  "Approved"),
    (25000, 8000, 80000, 24,  "Declined"),
    (2500,  0,    10000, 12,  "Declined"),
    (15000, 3500, 30000, 12,  "Conditional"),
]

print("Running decision engine tests...\n")
all_pass = True
for income, debt, loan, term, expected in tests:
    decision, reason, dti = make_decision(income, debt, loan, term)
    status = "✓ PASS" if decision == expected else "✗ FAIL"
    if decision != expected:
        all_pass = False
    print(f"{status}  Income:R{income}  Debt:R{debt}  Loan:R{loan}  "
          f"→ {decision} (DTI:{dti}%)  expected:{expected}")
    if decision != expected:
        print(f"       Reason: {reason}")

print(f"\n{'All tests passed.' if all_pass else 'Some tests failed.'}")

/* ════════════════════════════════════════════════════════
   LoanCheck — Frontend logic (Phase 2 — backend connected)
   All decisions now go to Flask API → SQLite database
   ════════════════════════════════════════════════════════ */

const API = "https://loan-eligibility-checker-e9rn.onrender.com/api";  // same server serves both frontend and API

const MONTHLY_RATE = 0.015;
const DTI_SAFE     = 0.30;
const DTI_CAUTION  = 0.43;

// ── INIT ───────────────────────────────────────────────
async function init() {
  ['monthlyIncome','existingDebt','loanAmount','loanTerm'].forEach(id => {
    document.getElementById(id).addEventListener('input', updatePreview);
  });
  await loadStats();
  await loadHistory();
}

// ── LIVE PREVIEW (still runs locally — no API call needed) ──
function updatePreview() {
  const income  = parseFloat(document.getElementById('monthlyIncome').value) || 0;
  const debt    = parseFloat(document.getElementById('existingDebt').value)  || 0;
  const amount  = parseFloat(document.getElementById('loanAmount').value)    || 0;
  const term    = parseInt(document.getElementById('loanTerm').value)        || 12;

  const repayment = calcRepayment(amount, term);
  const totalDebt = debt + repayment;
  const dti       = income > 0 ? totalDebt / income : 0;
  const dtiPct    = Math.min(100, Math.round(dti * 100));

  document.getElementById('previewRepayment').textContent = 'R' + fmt(repayment);
  document.getElementById('previewTotalDebt').textContent = 'R' + fmt(totalDebt);
  document.getElementById('previewDTI').textContent       = dtiPct + '%';

  const bar = document.getElementById('dtiBarFill');
  bar.style.width      = dtiPct + '%';
  bar.style.background = dti > DTI_CAUTION ? '#dc2626'
                       : dti > DTI_SAFE    ? '#d97706'
                       : '#059669';
}

// ── SUBMIT → SEND TO BACKEND ───────────────────────────
async function submitApplication() {
  const name    = document.getElementById('applicantName').value.trim();
  const income  = parseFloat(document.getElementById('monthlyIncome').value);
  const debt    = parseFloat(document.getElementById('existingDebt').value) || 0;
  const amount  = parseFloat(document.getElementById('loanAmount').value);
  const term    = parseInt(document.getElementById('loanTerm').value);
  const purpose = document.getElementById('loanPurpose').value;

  // client-side validation before hitting the API
  if (!name)               { showToast('Please enter the applicant name.', 'red');    return; }
  if (!income || income<=0){ showToast('Please enter a valid monthly income.', 'red'); return; }
  if (!amount || amount<=0){ showToast('Please enter a valid loan amount.', 'red');   return; }

  // disable button while waiting
  const btn = document.getElementById('submitBtn');
  btn.textContent = 'Checking...';
  btn.disabled    = true;

  try {
    // ── THIS IS THE KEY NEW STEP ───────────────────────
    // Instead of saving to localStorage, we send a POST
    // request to our Flask backend.
    const response = await fetch(`${API}/apply`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name,
        income,
        existingDebt: debt,
        loanAmount:   amount,
        termMonths:   term,
        purpose
      })
    });

    if (!response.ok) {
      const err = await response.json();
      showToast(err.error || 'Server error. Is the backend running?', 'red');
      return;
    }

    // backend returns the decision
    const result = await response.json();

    showResult(result);
    await loadStats();
    await loadHistory();

    showToast(
      result.decision === 'Approved'    ? 'Application approved.'           :
      result.decision === 'Conditional' ? 'Conditional — review required.'  :
                                          'Application declined.',
      result.decision === 'Approved'    ? 'green' :
      result.decision === 'Conditional' ? 'amber' : 'red'
    );

  } catch (err) {
    // This fires if the backend is not running at all
    showToast('Cannot reach server. Make sure backend is running.', 'red');
    console.error(err);
  } finally {
    btn.textContent = 'Check eligibility';
    btn.disabled    = false;
  }
}

// ── SHOW RESULT ────────────────────────────────────────
function showResult(r) {
  document.getElementById('emptyPanel').style.display  = 'none';
  const panel = document.getElementById('resultPanel');
  panel.style.display = 'block';

  const badgeClass =
    r.decision === 'Approved'    ? 'badge-approved' :
    r.decision === 'Conditional' ? 'badge-caution'  : 'badge-declined';

  document.getElementById('resultBadge').className   = 'result-badge ' + badgeClass;
  document.getElementById('resultBadge').textContent  = r.decision;
  document.getElementById('resultName').textContent   = r.name;
  document.getElementById('resultReason').textContent = r.reason;

  document.getElementById('resultDetails').innerHTML = `
    <div class="detail-stat">
      <div class="detail-stat-label">Monthly repayment</div>
      <div class="detail-stat-value">R${fmt(r.repayment)}</div>
    </div>
    <div class="detail-stat">
      <div class="detail-stat-label">Debt-to-income</div>
      <div class="detail-stat-value">${r.dtiPercent}%</div>
    </div>
    <div class="detail-stat">
      <div class="detail-stat-label">Total monthly debt</div>
      <div class="detail-stat-value">R${fmt(r.totalDebt)}</div>
    </div>
    <div class="detail-stat">
      <div class="detail-stat-label">Loan term</div>
      <div class="detail-stat-value">${r.termMonths} months</div>
    </div>
  `;
}

// ── LOAD STATS FROM BACKEND ────────────────────────────
async function loadStats() {
  try {
    const res   = await fetch(`${API}/stats`);
    const stats = await res.json();
    document.getElementById('heroApproved').textContent = stats.Approved    || 0;
    document.getElementById('heroDeclined').textContent = stats.Declined    || 0;
    document.getElementById('heroTotal').textContent    = stats.total       || 0;
  } catch { /* backend not running yet — silently skip */ }
}

// ── LOAD HISTORY FROM BACKEND ──────────────────────────
async function loadHistory() {
  const list = document.getElementById('historyList');
  try {
    const res  = await fetch(`${API}/applications`);
    const apps = await res.json();

    if (!apps.length) {
      list.innerHTML = '<div class="history-empty">No applications yet.</div>';
      return;
    }

    list.innerHTML = apps.slice(0, 8).map(a => {
      const histClass =
        a.decision === 'Approved'    ? 'hb-approved' :
        a.decision === 'Conditional' ? 'hb-caution'  : 'hb-declined';
      return `
        <div class="history-item">
          <div class="history-left">
            <div class="history-name">${a.name}</div>
            <div class="history-meta">${a.purpose} · ${a.created_at.split(' ')[0]}</div>
          </div>
          <div class="history-right">
            <div class="history-amount">R${fmt(a.loan_amount)}</div>
            <span class="history-badge ${histClass}">${a.decision}</span>
          </div>
        </div>`;
    }).join('');

  } catch {
    list.innerHTML = '<div class="history-empty">Start the backend to load history.</div>';
  }
}

// ── CLEAR FORM ─────────────────────────────────────────
function clearForm() {
  ['applicantName','monthlyIncome','existingDebt','loanAmount'].forEach(id => {
    document.getElementById(id).value = '';
  });
  document.getElementById('loanTerm').value    = '12';
  document.getElementById('loanPurpose').value = 'Personal';
  updatePreview();
  document.getElementById('resultPanel').style.display = 'none';
  document.getElementById('emptyPanel').style.display  = 'block';
}

// ── CLEAR HISTORY ──────────────────────────────────────
async function clearHistory() {
  if (!confirm('Clear all application history from the database?')) return;
  try {
    await fetch(`${API}/applications`, { method: 'DELETE' });
    await loadStats();
    await loadHistory();
    showToast('History cleared from database.', 'amber');
  } catch {
    showToast('Could not reach backend.', 'red');
  }
}

// ── HELPERS ────────────────────────────────────────────
function calcRepayment(principal, termMonths) {
  if (!principal || !termMonths) return 0;
  const r = MONTHLY_RATE;
  return Math.round(principal * (r * Math.pow(1+r, termMonths)) / (Math.pow(1+r, termMonths)-1) * 100) / 100;
}

function fmt(n) {
  return Number(n).toLocaleString('en-ZA', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function showToast(msg, color) {
  const toast = document.getElementById('toast');
  document.getElementById('toastMsg').textContent = msg;
  document.getElementById('toastDot').style.background =
    color === 'green' ? '#059669' :
    color === 'red'   ? '#dc2626' :
    color === 'amber' ? '#d97706' : '#6b7280';
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 3500);
}

init();

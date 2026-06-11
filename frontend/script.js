/* PSL 2026 Analytics — Frontend Script */

const API = 'http://localhost:5000';
let ALL_TEAMS   = [];
let ALL_PLAYERS = [];
let ALL_VENUES  = [];

// ── Boot ──────────────────────────────────────────────────────────────────
async function init() {
  await checkHealth();
  await loadTeams();
  await loadVenues();
  await loadPlayers();
}

async function checkHealth() {
  try {
    const r = await fetch(`${API}/health`);
    const d = await r.json();
    const b = document.getElementById('apiBadge');
    b.textContent = `✅ Live | Win: ${d.win_model} | Score: ${d.score_model}`;
    b.classList.add('ok');
  } catch {
    const b = document.getElementById('apiBadge');
    b.textContent = '⚠️ Backend offline';
    b.classList.add('err');
  }
}

async function loadTeams() {
  try {
    const r = await fetch(`${API}/teams`);
    const d = await r.json();
    ALL_TEAMS = d.teams;
  } catch {
    ALL_TEAMS = [
      {name:'Peshawar Zalmi',code:'PSZ',city:'Peshawar',titles:2,wins:11,position:'1st'},
      {name:'Islamabad United',code:'ISU',city:'Islamabad',titles:3,wins:9,position:'2nd'},
      {name:'Multan Sultans',code:'MS',city:'Multan',titles:0,wins:8,position:'3rd'},
      {name:'Hyderabad Kingsmen',code:'HHK',city:'Hyderabad',titles:0,wins:8,position:'4th'},
      {name:'Lahore Qalandars',code:'LHQ',city:'Lahore',titles:3,wins:7,position:'5th'},
      {name:'Karachi Kings',code:'KRK',city:'Karachi',titles:1,wins:5,position:'6th'},
      {name:'Quetta Gladiators',code:'QTG',city:'Quetta',titles:1,wins:4,position:'7th'},
      {name:'Pindiz',code:'RWP',city:'Rawalpindi',titles:0,wins:3,position:'8th'},
      {name:'Sialkot Stallionz',code:'SS',city:'Sialkot',titles:0,wins:2,position:'N/A'},
    ];
  }

  // Populate all team dropdowns
  ['winBatTeam','winBowlTeam','scoreBatTeam','scoreBowlTeam','formTeamFilter'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    const isFilter = id === 'formTeamFilter';
    if (!isFilter) el.innerHTML = '<option value="">— Select Team —</option>';
    ALL_TEAMS.forEach(t => {
      const o = document.createElement('option');
      o.value = t.name; o.textContent = t.name;
      el.appendChild(o);
    });
  });
}

async function loadVenues() {
  try {
    const r = await fetch(`${API}/venues`);
    const d = await r.json();
    ALL_VENUES = d.venues;
  } catch {
    ALL_VENUES = ['Gaddafi Stadium','National Bank Cricket Arena',
                   'Rawalpindi Cricket Stadium','Iqbal Stadium'];
  }
  ['winVenue','scoreVenue'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    ALL_VENUES.forEach(v => {
      const o = document.createElement('option'); o.value = o.textContent = v;
      el.appendChild(o);
    });
  });
}

async function loadPlayers() {
  try {
    const r = await fetch(`${API}/players`);
    const d = await r.json();
    ALL_PLAYERS = d.players;
  } catch {
    ALL_PLAYERS = [];
  }
  renderPlayers(ALL_PLAYERS);
}

// ── Tabs ──────────────────────────────────────────────────────────────────
function switchTab(name, el) {
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById(`tab-${name}`).classList.add('active');
  el.classList.add('active');
}

// ── WIN PROBABILITY ───────────────────────────────────────────────────────
function loadTeamCard(side) {
  const sel   = side === 'bat' ? 'winBatTeam'  : 'winBowlTeam';
  const cardId = side === 'bat' ? 'batCard'    : 'bowlCard';
  const name  = document.getElementById(sel).value;
  const card  = document.getElementById(cardId);
  if (!name) { card.style.display = 'none'; return; }

  const t = ALL_TEAMS.find(x => x.name === name);
  if (!t) return;
  card.style.display = 'block';
  card.innerHTML = `
    <div class="tc-name">${t.name}</div>
    <div class="tc-row"><span class="tc-label">PSL Titles</span><span class="tc-val">${t.titles} 🏆</span></div>
    <div class="tc-row"><span class="tc-label">2026 Wins</span><span class="tc-val">${t.wins}</span></div>
    <div class="tc-row"><span class="tc-label">2026 Position</span><span class="tc-val">${t.position}</span></div>
  `;
}

async function predictWin() {
  const bat  = document.getElementById('winBatTeam').value;
  const bowl = document.getElementById('winBowlTeam').value;
  if (!bat || !bowl)  { showToast('Please select both teams'); return; }
  if (bat === bowl)   { showToast('Teams must be different!'); return; }

  const venue      = document.getElementById('winVenue').value;
  const toss       = document.getElementById('winTossWinner').value;
  const btn        = document.querySelector('#tab-win .predict-btn');
  btn.disabled = true; btn.textContent = '⏳ Predicting…';

  try {
    const r = await fetch(`${API}/predict/win`, {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ bat_team: bat, bowl_team: bowl, venue, toss_winner: toss }),
    });
    const d = await r.json();
    showWinResult(d);
  } catch {
    // Offline demo
    const prob = 50 + (Math.random() * 30 - 15) + (toss === 'bat' ? 5 : -5);
    showWinResult({
      bat_team: bat, bowl_team: bowl,
      bat_win_prob: Math.round(prob * 10) / 10,
      bowl_win_prob: Math.round((100 - prob) * 10) / 10,
      predicted_winner: prob >= 50 ? bat : bowl,
      model: 'Demo (offline)',
    });
  } finally {
    btn.disabled = false; btn.textContent = '🔮 Predict Winner';
  }
}

function showWinResult(d) {
  document.getElementById('winnerCrown').textContent = `🏆 ${d.predicted_winner} will win`;
  document.getElementById('probBatLabel').textContent  = d.bat_team;
  document.getElementById('probBowlLabel').textContent = d.bowl_team;
  document.getElementById('probBatPct').textContent    = `${d.bat_win_prob}%`;
  document.getElementById('probBowlPct').textContent   = `${d.bowl_win_prob}%`;
  document.getElementById('winModelTag').textContent   = `Model: ${d.model}`;

  const res = document.getElementById('winResult');
  res.style.display = 'block';
  setTimeout(() => {
    document.getElementById('probBatBar').style.width  = `${d.bat_win_prob}%`;
    document.getElementById('probBowlBar').style.width = `${d.bowl_win_prob}%`;
  }, 50);
  res.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ── SCORE PREDICTOR ───────────────────────────────────────────────────────
function toggleTarget() {
  const inning = document.getElementById('scoreInning').value;
  document.getElementById('targetRow').style.display = inning === '2' ? 'grid' : 'none';
}

async function predictScore() {
  const bat   = document.getElementById('scoreBatTeam').value;
  const bowl  = document.getElementById('scoreBowlTeam').value;
  if (!bat || !bowl)  { showToast('Please select both teams'); return; }
  if (bat === bowl)   { showToast('Teams must be different!'); return; }

  const venue  = document.getElementById('scoreVenue').value;
  const inning = parseInt(document.getElementById('scoreInning').value);
  const score  = parseFloat(document.getElementById('currentScore').value) || 0;
  const wkts   = parseFloat(document.getElementById('wicketsFallen').value) || 0;
  const overs  = parseFloat(document.getElementById('oversCompleted').value) || 0;
  const target = inning === 2 ? parseFloat(document.getElementById('targetScore').value) || 0 : 0;

  if (overs > 20) { showToast('Overs cannot exceed 20'); return; }
  if (wkts > 10)  { showToast('Wickets cannot exceed 10'); return; }

  const btn = document.querySelector('#tab-score .predict-btn');
  btn.disabled = true; btn.textContent = '⏳ Projecting…';

  try {
    const r = await fetch(`${API}/predict/score`, {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ bat_team: bat, bowl_team: bowl, venue,
                             current_score: score, wickets_fallen: wkts,
                             overs_completed: overs, inning, target }),
    });
    const d = await r.json();
    showScoreResult(d, inning, target);
  } catch {
    // Offline projection
    const overs_left = 20 - overs;
    const rr = overs > 0 ? score / overs : 8;
    const bonus = Math.max(0, (10 - wkts) * 2);
    const proj = Math.round(score + (rr + bonus * 0.1) * overs_left);
    showScoreResult({
      predicted_score: proj, current_score: score,
      current_rr: Math.round(rr * 100) / 100,
      projected_rr: Math.round((rr + 0.3) * 100) / 100,
      overs_remaining: overs_left,
      runs_needed: inning === 2 ? target - score : undefined,
      rrr: inning === 2 && overs_left > 0 ? Math.round((target - score) / overs_left * 100) / 100 : undefined,
      chase_outlook: inning === 2 ? 'Close' : undefined,
      model: 'Demo (offline)',
    }, inning, target);
  } finally {
    btn.disabled = false; btn.textContent = '📈 Project Score';
  }
}

function showScoreResult(d, inning, target) {
  document.getElementById('projScore').textContent     = d.predicted_score;
  document.getElementById('projScoreSub').textContent  = `from ${d.current_score} currently`;
  document.getElementById('currentRR').textContent     = d.current_rr;
  document.getElementById('projRR').textContent        = d.projected_rr;
  document.getElementById('scoreModelTag').textContent = `Model: ${d.model}`;

  const rrrCard = document.getElementById('rrrCard');
  const outlook  = document.getElementById('chaseOutlook');

  if (inning === 2 && d.rrr !== undefined) {
    rrrCard.style.display = 'block';
    document.getElementById('rrr').textContent = d.rrr;
    if (d.chase_outlook) {
      outlook.style.display = 'block';
      outlook.textContent = `Chase Outlook: ${d.chase_outlook}`;
      outlook.className = `chase-outlook chase-${d.chase_outlook}`;
    }
  } else {
    rrrCard.style.display = 'none';
    outlook.style.display = 'none';
  }

  const res = document.getElementById('scoreResult');
  res.style.display = 'block';
  res.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ── PLAYER FORM ───────────────────────────────────────────────────────────
function filterPlayers() {
  const team   = document.getElementById('formTeamFilter').value;
  const role   = document.getElementById('formRoleFilter').value;
  const rating = document.getElementById('formRatingFilter').value;

  let filtered = ALL_PLAYERS;
  if (team)   filtered = filtered.filter(p => p.team === team);
  if (role)   filtered = filtered.filter(p => p.role === role || p.role.includes(role));
  if (rating) filtered = filtered.filter(p => p.form_rating.includes(rating));
  renderPlayers(filtered);
}

function getFormClass(rating) {
  if (rating.includes('HOT'))     return 'hot';
  if (rating.includes('GOOD'))    return 'good';
  if (rating.includes('AVERAGE')) return 'average';
  return 'poor';
}

function getBarColor(rating) {
  if (rating.includes('HOT'))     return 'linear-gradient(90deg,#005530,#00ff88)';
  if (rating.includes('GOOD'))    return 'linear-gradient(90deg,#005588,#4db8ff)';
  if (rating.includes('AVERAGE')) return 'linear-gradient(90deg,#886600,#ffd700)';
  return 'linear-gradient(90deg,#660022,#ff4d6d)';
}

function renderPlayers(players) {
  const grid = document.getElementById('playerGrid');
  if (!players.length) {
    grid.innerHTML = '<div class="empty-state">No players found matching the filters.</div>';
    return;
  }

  grid.innerHTML = players.map(p => {
    const cls   = getFormClass(p.form_rating);
    const color = getBarColor(p.form_rating);
    const isBowler = p.wickets > 0;
    const last5 = isBowler ? p.last5_wickets : p.last5_runs;
    const maxVal = Math.max(...last5, 1);

    const barsHtml = last5.map(v => {
      const h = Math.max(8, Math.round((v / maxVal) * 32));
      return `<div class="l5-bar" style="height:${h}px;background:${color}"></div>`;
    }).join('');

    return `
    <div class="player-card ${cls}" onclick="openPlayerModal('${p.name.replace(/'/g,"\\'")}')">
      <div class="pc-top">
        <div>
          <div class="pc-name">${p.name}</div>
          <div class="pc-team">${p.team} · ${p.role}</div>
        </div>
        <div class="pc-rating rating-${p.form_rating.split(' ')[0]}">${p.form_rating}</div>
      </div>
      <div class="pc-score-bar">
        <div class="pc-score-fill" style="width:${p.form_score}%;background:${color}"></div>
      </div>
      <div class="pc-stats">
        ${isBowler ? `
          <div class="pc-stat"><div class="pc-stat-label">Wickets</div><div class="pc-stat-value">${p.wickets}</div></div>
          <div class="pc-stat"><div class="pc-stat-label">Economy</div><div class="pc-stat-value">${p.economy || '—'}</div></div>
        ` : ''}
        <div class="pc-stat"><div class="pc-stat-label">Runs</div><div class="pc-stat-value">${p.runs}</div></div>
        <div class="pc-stat"><div class="pc-stat-label">Strike Rate</div><div class="pc-stat-value">${p.strike_rate}</div></div>
      </div>
      <div class="pc-last5">
        <div class="pc-last5-label">${isBowler ? 'Last 5 — Wickets' : 'Last 5 — Runs'}</div>
        <div class="pc-last5-bars">${barsHtml}</div>
      </div>
    </div>`;
  }).join('');
}

function openPlayerModal(name) {
  const p = ALL_PLAYERS.find(x => x.name === name);
  if (!p) return;
  const cls   = getFormClass(p.form_rating);
  const color = getBarColor(p.form_rating);
  const isBowler = p.wickets > 0;
  const last5runs = p.last5_runs;
  const last5wkts = p.last5_wickets;
  const maxR = Math.max(...last5runs, 1);
  const maxW = Math.max(...last5wkts, 1);

  document.getElementById('modalContent').innerHTML = `
    <div class="modal-player-name">${p.name}</div>
    <div class="modal-team">${p.team} · ${p.role}</div>
    <div class="modal-rating rating-${p.form_rating.split(' ')[0]}">${p.form_rating} · Form Score: ${p.form_score}/100</div>
    
    <div class="modal-stats-grid">
      <div class="modal-stat"><div class="ms-label">Season Runs</div><div class="ms-value">${p.runs}</div></div>
      <div class="modal-stat"><div class="ms-label">Batting Avg</div><div class="ms-value">${p.avg_bat}</div></div>
      <div class="modal-stat"><div class="ms-label">Strike Rate</div><div class="ms-value">${p.strike_rate}</div></div>
      <div class="modal-stat"><div class="ms-label">Player of Match</div><div class="ms-value">${p.potm_count} 🌟</div></div>
      ${isBowler ? `
        <div class="modal-stat"><div class="ms-label">Wickets</div><div class="ms-value">${p.wickets}</div></div>
        <div class="modal-stat"><div class="ms-label">Economy</div><div class="ms-value">${p.economy}</div></div>
      ` : ''}
    </div>

    <div class="modal-last5">
      <h4>Last 5 Matches — Batting</h4>
      <div class="last5-list">
        ${last5runs.map((v, i) => `
          <div class="l5-row">
            <span class="l5-label">Match ${i+1}</span>
            <div class="l5-track"><div class="l5-fill" style="width:${Math.round(v/maxR*100)}%;background:${color}"></div></div>
            <span class="l5-val">${v}</span>
          </div>`).join('')}
      </div>
      ${isBowler ? `
        <h4 style="margin-top:16px">Last 5 Matches — Bowling</h4>
        <div class="last5-list">
          ${last5wkts.map((v, i) => `
            <div class="l5-row">
              <span class="l5-label">Match ${i+1}</span>
              <div class="l5-track"><div class="l5-fill" style="width:${Math.round(v/maxW*100)}%;background:#4db8ff"></div></div>
              <span class="l5-val">${v}w</span>
            </div>`).join('')}
        </div>
      ` : ''}
    </div>
  `;

  document.getElementById('playerModal').classList.add('open');
  document.getElementById('playerModal').style.display = 'flex';
}

function closeModal(e) {
  if (e.target === document.getElementById('playerModal')) {
    document.getElementById('playerModal').style.display = 'none';
    document.getElementById('playerModal').classList.remove('open');
  }
}

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.style.display = 'block';
  setTimeout(() => { t.style.display = 'none'; }, 3500);
}

document.addEventListener('DOMContentLoaded', init);

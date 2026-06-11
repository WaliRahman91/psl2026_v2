"""
PSL 2026 Analytics API — Flask Backend
Endpoints:
  GET  /teams              → all team names
  GET  /venues             → all venues
  GET  /players            → all players + form data
  GET  /players/<name>     → single player form detail
  POST /predict/win        → win probability
  POST /predict/score      → score prediction
  GET  /health             → health check
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import pickle, os, json
import pandas as pd
import numpy as np

app = Flask(__name__)
CORS(app)

BASE    = os.path.dirname(__file__)
CLEAN   = os.path.join(BASE, '..', 'data', 'cleaned')

# ── Load models ──────────────────────────────────────────────────────────
with open(os.path.join(BASE, 'win_model.pkl'),   'rb') as f: WIN   = pickle.load(f)
with open(os.path.join(BASE, 'score_model.pkl'), 'rb') as f: SCORE = pickle.load(f)

# ── Load data ─────────────────────────────────────────────────────────────
players_df = pd.read_csv(os.path.join(CLEAN, 'players_clean.csv'))
form_df    = pd.read_csv(os.path.join(CLEAN, 'player_form.csv'))
teams_df   = pd.read_csv(os.path.join(CLEAN, 'teams_clean.csv'))
matches_df = pd.read_csv(os.path.join(CLEAN, 'matches_clean.csv'))
auction_df = pd.read_csv(os.path.join(CLEAN, 'auction_clean.csv'))

VENUE_MAP = {
    'Gaddafi Stadium': 0,
    'National Bank Cricket Arena': 1,
    'Rawalpindi Cricket Stadium': 2,
    'Iqbal Stadium': 3,
}

VENUES = list(VENUE_MAP.keys())
TEAMS  = sorted(teams_df['team_name'].tolist())


def team_stats(team_name):
    p  = players_df[players_df['team'] == team_name]
    a  = auction_df[auction_df['team'] == team_name]
    t  = teams_df[teams_df['team_name'] == team_name]
    bowlers = p[p['wickets'] > 0]
    return {
        'avg_team_sr':       float(p['strike_rate'].mean() or 0),
        'avg_team_bat_avg':  float(p['avg_bat'].mean() or 0),
        'total_team_runs':   float(p['runs'].sum()),
        'total_sixes':       float(p['sixes'].sum()),
        'avg_team_economy':  float(bowlers['economy'].mean() or 8),
        'total_wickets':     float(p['wickets'].sum()),
        'total_spend':       float(a['sold_price_pkr_lakh'].sum() if not a.empty else 0),
        'overseas_count':    float(a['is_overseas'].sum() if not a.empty else 0),
        'psl_titles':        float(t['psl_titles'].values[0] if not t.empty else 0),
        'seasons_in_psl':    float(t['seasons_in_psl'].values[0] if not t.empty else 0),
    }


# ── /health ───────────────────────────────────────────────────────────────
@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'win_model': WIN['model_name'],
                    'score_model': SCORE['model_name']})


# ── /teams ────────────────────────────────────────────────────────────────
@app.route('/teams')
def get_teams():
    data = []
    for _, row in teams_df.iterrows():
        wins = matches_df[matches_df['winner'] == row['team_name']].shape[0]
        data.append({
            'name':    row['team_name'],
            'code':    row['short_code'],
            'city':    row['city'],
            'titles':  int(row['psl_titles']),
            'wins':    wins,
            'position': row['league_position_2026'],
        })
    return jsonify({'teams': data})


# ── /venues ───────────────────────────────────────────────────────────────
@app.route('/venues')
def get_venues():
    return jsonify({'venues': VENUES})


# ── /players ──────────────────────────────────────────────────────────────
@app.route('/players')
def get_players():
    team = request.args.get('team', '')
    df = form_df.copy()
    if team:
        df = df[df['team'] == team]
    result = []
    for _, r in df.iterrows():
        result.append({
            'name':         r['player_name'],
            'team':         r['team'],
            'role':         r['role'],
            'form_score':   float(r['form_score']),
            'form_rating':  r['form_rating'],
            'runs':         int(r['runs']),
            'avg_bat':      float(r['avg_bat']),
            'strike_rate':  float(r['strike_rate']),
            'wickets':      int(r['wickets']),
            'economy':      float(r['economy']),
            'last5_runs':   json.loads(r['last5_runs']) if isinstance(r['last5_runs'], str) else r['last5_runs'],
            'last5_wickets':json.loads(r['last5_wickets']) if isinstance(r['last5_wickets'], str) else r['last5_wickets'],
            'potm_count':   int(r['potm_count']),
        })
    result.sort(key=lambda x: x['form_score'], reverse=True)
    return jsonify({'players': result})


# ── /predict/win ──────────────────────────────────────────────────────────
@app.route('/predict/win', methods=['POST'])
def predict_win():
    """
    Body: { bat_team, bowl_team, venue, toss_winner (bat_team|bowl_team) }
    """
    d = request.get_json(force=True)
    bat_team  = d.get('bat_team')
    bowl_team = d.get('bowl_team')
    venue     = d.get('venue', 'Gaddafi Stadium')

    s1 = team_stats(bat_team)
    s2 = team_stats(bowl_team)

    feat_order = WIN['features']
    row = {'venue_enc': VENUE_MAP.get(venue, 0)}
    base_keys = ['avg_team_sr','avg_team_bat_avg','total_team_runs','total_sixes',
                 'avg_team_economy','total_wickets','total_spend','overseas_count',
                 'psl_titles','seasons_in_psl']
    for k in base_keys:
        row[f'diff_{k}'] = s1.get(k, 0) - s2.get(k, 0)

    X = np.array([row[f] for f in feat_order]).reshape(1, -1)
    prob = WIN['pipeline'].predict_proba(X)[0]

    return jsonify({
        'bat_team':       bat_team,
        'bowl_team':      bowl_team,
        'bat_win_prob':   round(float(prob[1]) * 100, 1),
        'bowl_win_prob':  round(float(prob[0]) * 100, 1),
        'predicted_winner': bat_team if prob[1] >= 0.5 else bowl_team,
        'model':          WIN['model_name'],
    })


# ── /predict/score ────────────────────────────────────────────────────────
@app.route('/predict/score', methods=['POST'])
def predict_score():
    """
    Body: { bat_team, bowl_team, venue, current_score, wickets_fallen,
            overs_completed, inning(1|2) }
    Returns projected final score + run rate needed to win (inning 2).
    """
    d = request.get_json(force=True)
    bat_team  = d.get('bat_team')
    bowl_team = d.get('bowl_team')
    venue     = d.get('venue', 'Gaddafi Stadium')
    cur_score = float(d.get('current_score', 0))
    wkts      = float(d.get('wickets_fallen', 0))
    overs     = float(d.get('overs_completed', 0))
    inning    = int(d.get('inning', 1))
    target    = float(d.get('target', 0))  # only for inning 2

    s_bat  = team_stats(bat_team)
    s_bowl = team_stats(bowl_team)
    cur_rr = round(cur_score / overs, 2) if overs > 0 else 0

    row = {
        'venue_enc':        VENUE_MAP.get(venue, 0),
        'inning':           inning,
        'snap_over':        overs,
        'current_score':    cur_score,
        'wickets_fallen':   wkts,
        'current_rr':       cur_rr,
        'overs_remaining':  round(20 - overs, 1),
        'bat_avg_sr':       s_bat['avg_team_sr'],
        'bat_avg_avg':      s_bat['avg_team_bat_avg'],
        'bat_total_runs':   s_bat['total_team_runs'],
        'bowl_avg_economy': s_bowl['avg_team_economy'],
        'bowl_total_wkts':  s_bowl['total_wickets'],
        'bat_psl_titles':   s_bat['psl_titles'],
        'final_score':      0,
    }

    feat_order = SCORE['features']
    X = np.array([row[f] for f in feat_order]).reshape(1, -1)
    predicted = float(SCORE['pipeline'].predict(X)[0])
    predicted = max(predicted, cur_score)  # can't score less than current

    overs_left = 20 - overs
    proj_rr = round((predicted - cur_score) / overs_left, 2) if overs_left > 0 else 0

    resp = {
        'bat_team':        bat_team,
        'bowl_team':       bowl_team,
        'predicted_score': round(predicted),
        'current_score':   int(cur_score),
        'current_rr':      cur_rr,
        'projected_rr':    proj_rr,
        'overs_remaining': overs_left,
        'model':           SCORE['model_name'],
    }

    if inning == 2 and target > 0:
        runs_needed = target - cur_score
        resp['runs_needed'] = int(runs_needed)
        resp['rrr'] = round(runs_needed / overs_left, 2) if overs_left > 0 else 999
        resp['chase_outlook'] = (
            'Comfortable' if proj_rr > resp['rrr'] + 0.5
            else 'Close' if abs(proj_rr - resp['rrr']) <= 0.5
            else 'Difficult'
        )

    return jsonify(resp)


if __name__ == '__main__':
    print(f"🏏 PSL 2026 API | Win: {WIN['model_name']} | Score: {SCORE['model_name']}")
    app.run(debug=True, host='0.0.0.0', port=5000)

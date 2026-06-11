"""
PSL 2026 — Feature Engineering Module
Builds 3 model datasets:
  1. Win probability dataset
  2. Score prediction dataset
  3. Player form dataset (already in data_cleaning)
"""

import pandas as pd
import numpy as np
import os

CLEAN = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned')


def load_clean():
    m = pd.read_csv(os.path.join(CLEAN, 'matches_clean.csv'), parse_dates=['date'])
    p = pd.read_csv(os.path.join(CLEAN, 'players_clean.csv'))
    a = pd.read_csv(os.path.join(CLEAN, 'auction_clean.csv'))
    t = pd.read_csv(os.path.join(CLEAN, 'teams_clean.csv'))
    f = pd.read_csv(os.path.join(CLEAN, 'player_form.csv'))
    return m, p, a, t, f


# ── Team-level aggregated stats ────────────────────────────────────────────
def team_stats(players, auction, teams):
    bat = players.groupby('team').agg(
        avg_team_sr       = ('strike_rate', 'mean'),
        avg_team_bat_avg  = ('avg_bat', 'mean'),
        total_team_runs   = ('runs', 'sum'),
        total_sixes       = ('sixes', 'sum'),
    ).reset_index()

    bowl = players[players['wickets'] > 0].groupby('team').agg(
        avg_team_economy  = ('economy', 'mean'),
        avg_team_bowl_avg = ('avg_bowl', 'mean'),
        total_wickets     = ('wickets', 'sum'),
    ).reset_index()

    spend = auction.groupby('team').agg(
        total_spend       = ('sold_price_pkr_lakh', 'sum'),
        overseas_count    = ('is_overseas', 'sum'),
    ).reset_index()

    ts = bat.merge(bowl, on='team', how='left')\
            .merge(spend, on='team', how='left')\
            .merge(teams[['team_name','psl_titles','seasons_in_psl']], 
                   left_on='team', right_on='team_name', how='left')\
            .drop(columns=['team_name'])
    ts.fillna(0, inplace=True)
    return ts


# ── Win probability dataset ────────────────────────────────────────────────
def build_win_dataset(matches, ts):
    """One row per match. Features = differential team stats + venue + toss."""
    VENUE_MAP = {
        'Gaddafi Stadium': 0,
        'National Bank Cricket Arena': 1,
        'Rawalpindi Cricket Stadium': 2,
        'Iqbal Stadium': 3,
    }

    rows = []
    for _, m in matches.iterrows():
        t1 = ts[ts['team'] == m['batting_first_team']]
        t2 = ts[ts['team'] == m['chasing_team']]
        if t1.empty or t2.empty:
            continue
        t1, t2 = t1.iloc[0], t2.iloc[0]

        feat_cols = ['avg_team_sr','avg_team_bat_avg','total_team_runs',
                     'total_sixes','avg_team_economy','total_wickets',
                     'total_spend','overseas_count','psl_titles','seasons_in_psl']
        row = {'venue_enc': VENUE_MAP.get(m['venue'], 0)}
        for f in feat_cols:
            row[f'diff_{f}'] = float(t1.get(f, 0)) - float(t2.get(f, 0))
        row['batting_first_won'] = m['batting_first_won']
        rows.append(row)

    return pd.DataFrame(rows)


# ── Score prediction dataset ───────────────────────────────────────────────
def build_score_dataset(matches, ts):
    """
    Both innings per match.
    Features: batting team stats + bowling team stats + venue + overs_remaining + wickets_fallen + current_rr
    Target: final_score
    """
    VENUE_MAP = {'Gaddafi Stadium': 0, 'National Bank Cricket Arena': 1,
                 'Rawalpindi Cricket Stadium': 2, 'Iqbal Stadium': 3}
    rows = []
    for _, m in matches.iterrows():
        for inning, bat_team, bowl_team, score, wkts, overs in [
            (1, m['batting_first_team'], m['chasing_team'],
             m['team1_score'], m['team1_wickets'], m['team1_overs']),
            (2, m['chasing_team'], m['batting_first_team'],
             m['team2_score'], m['team2_wickets'], m['team2_overs']),
        ]:
            tb = ts[ts['team'] == bat_team]
            tw = ts[ts['team'] == bowl_team]
            if tb.empty or tw.empty: continue
            tb, tw = tb.iloc[0], tw.iloc[0]

            # Simulate mid-match snapshots at different overs
            for snap_over in [6, 10, 15, 20]:
                if snap_over > overs: continue
                frac = snap_over / overs if overs > 0 else 0
                snap_score   = round(score * frac)
                snap_wkts    = round(wkts * frac)
                current_rr   = round(snap_score / snap_over, 2) if snap_over > 0 else 0
                overs_remain = round(20 - snap_over, 1)

                row = {
                    'venue_enc':        VENUE_MAP.get(m['venue'], 0),
                    'inning':           inning,
                    'snap_over':        snap_over,
                    'current_score':    snap_score,
                    'wickets_fallen':   snap_wkts,
                    'current_rr':       current_rr,
                    'overs_remaining':  overs_remain,
                    'bat_avg_sr':       tb['avg_team_sr'],
                    'bat_avg_avg':      tb['avg_team_bat_avg'],
                    'bat_total_runs':   tb['total_team_runs'],
                    'bowl_avg_economy': tw['avg_team_economy'],
                    'bowl_total_wkts':  tw['total_wickets'],
                    'bat_psl_titles':   tb['psl_titles'],
                    'final_score':      score,
                }
                rows.append(row)

    return pd.DataFrame(rows)


if __name__ == '__main__':
    from data_cleaning import load_raw, clean_matches, clean_players, clean_auction, clean_teams, build_player_form, save_cleaned

    m, p, a, t = load_raw()
    m = clean_matches(m);  p = clean_players(p)
    a = clean_auction(a);  t = clean_teams(t)
    form = build_player_form(m, p)
    save_cleaned(m, p, a, t, form)

    m2, p2, a2, t2, f2 = load_clean()
    ts = team_stats(p2, a2, t2)
    win_df   = build_win_dataset(m2, ts)
    score_df = build_score_dataset(m2, ts)

    win_df.to_csv(os.path.join(CLEAN, 'win_dataset.csv'),   index=False)
    score_df.to_csv(os.path.join(CLEAN, 'score_dataset.csv'), index=False)
    print(f"Win dataset:   {win_df.shape}")
    print(f"Score dataset: {score_df.shape}")
    print(f"Target balance (win): {win_df['batting_first_won'].value_counts().to_dict()}")

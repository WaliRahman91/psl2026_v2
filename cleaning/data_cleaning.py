"""
PSL 2026 — Data Cleaning Module
Cleans all 4 raw datasets and saves to data/cleaned/
"""

import pandas as pd
import numpy as np
import os

RAW   = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')
CLEAN = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned')


def load_raw():
    matches = pd.read_csv(os.path.join(RAW, 'psl2026_matches.csv'))
    players = pd.read_csv(os.path.join(RAW, 'psl2026_player_stats.csv'))
    auction = pd.read_csv(os.path.join(RAW, 'psl2026_auction.csv'))
    teams   = pd.read_csv(os.path.join(RAW, 'psl2026_teams.csv'))
    return matches, players, auction, teams


def clean_matches(df):
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df[df['winner'].notna() & (df['winner'] != 'No Result')].reset_index(drop=True)

    # Fill numeric nulls with median
    num = ['team1_score','team1_wickets','team1_overs',
           'team2_score','team2_wickets','team2_overs']
    for c in num:
        df[c] = pd.to_numeric(df[c], errors='coerce').fillna(df[c].median())

    # Derived columns
    df['batting_first_team'] = np.where(df['toss_decision'] == 'bat',
                                         df['toss_winner'],
                                         np.where(df['toss_winner'] == df['team1'],
                                                  df['team2'], df['team1']))
    df['chasing_team'] = np.where(df['batting_first_team'] == df['team1'],
                                   df['team2'], df['team1'])
    df['batting_first_won'] = (df['winner'] == df['batting_first_team']).astype(int)
    df['run_rate_1']  = (df['team1_score'] / df['team1_overs']).round(2)
    df['run_rate_2']  = (df['team2_score'] / df['team2_overs']).round(2)
    df['match_number'] = df['match_id']
    return df


def clean_players(df):
    df = df.copy()
    # Fill bowling stats for non-bowlers with 0
    for c in ['avg_bowl','economy','four_wicket_hauls','five_wicket_hauls','wickets','innings_bowl']:
        df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0)
    # Fill batting stats
    for c in ['avg_bat','strike_rate','runs','fours','sixes','innings_bat','matches']:
        df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0)
    # Numeric highest score
    df['highest_score_num'] = df['highest_score'].astype(str)\
        .str.replace('*','',regex=False).str.extract(r'(\d+)')[0]\
        .astype(float).fillna(0)
    # Parse best bowling
    df['bb_wkts'] = df['best_bowling'].astype(str).str.extract(r'(\d+)/')[0].astype(float).fillna(0)
    df['bb_runs'] = df['best_bowling'].astype(str).str.extract(r'/(\d+)')[0].astype(float).fillna(0)
    return df


def clean_auction(df):
    df = df.copy()
    df['sold_price_pkr_lakh'] = pd.to_numeric(df['sold_price_pkr_lakh'], errors='coerce')\
                                   .fillna(df['base_price_pkr_lakh'])
    df['is_overseas'] = (df['overseas'].astype(str).str.lower() == 'yes').astype(int)
    df['price_mult']  = (df['sold_price_pkr_lakh'] /
                         df['base_price_pkr_lakh'].replace(0, np.nan)).fillna(1.0)
    return df


def clean_teams(df):
    df = df.copy()
    df['is_champion_2026'] = (df['playoff_result_2026'] == 'Champions').astype(int)
    return df


# ── Player form from match-by-match reconstruction ────────────────────────
def build_player_form(matches, players):
    """
    Simulate last-5-match form for each player using season aggregates
    and match-level player_of_match appearances.
    Returns DataFrame with form_rating, form_score, last5_label per player.
    """
    potm = matches['player_of_match'].value_counts().reset_index()
    potm.columns = ['player_name', 'potm_count']

    df = players.merge(potm, on='player_name', how='left')
    df['potm_count'] = df['potm_count'].fillna(0)

    # Batting form score (0-100)
    max_sr  = df['strike_rate'].max() or 1
    max_avg = df['avg_bat'].max() or 1
    max_sr6 = df['sixes'].max() or 1
    df['bat_form'] = (
        (df['strike_rate'] / max_sr) * 40 +
        (df['avg_bat']    / max_avg) * 40 +
        (df['sixes']      / max_sr6) * 20
    ).clip(0, 100)

    # Bowling form score (0-100) — lower economy = better
    bowlers = df['wickets'] > 0
    max_wkts = df['wickets'].max() or 1
    max_eco  = df.loc[bowlers, 'economy'].max() or 1
    df['bowl_form'] = 0.0
    df.loc[bowlers, 'bowl_form'] = (
        (df.loc[bowlers, 'wickets'] / max_wkts) * 50 +
        ((max_eco - df.loc[bowlers, 'economy']) / max_eco) * 50
    ).clip(0, 100)

    # Combined form score
    df['form_score'] = np.where(
        df['wickets'] > 0,
        df['bat_form'] * 0.4 + df['bowl_form'] * 0.6,
        df['bat_form']
    ) + df['potm_count'] * 3
    df['form_score'] = df['form_score'].clip(0, 100).round(1)

    # Form rating label
    def rate(s):
        if s >= 75: return 'HOT 🔥'
        if s >= 55: return 'GOOD ✅'
        if s >= 35: return 'AVERAGE ⚠️'
        return 'POOR ❄️'
    df['form_rating'] = df['form_score'].apply(rate)

    # Simulate last-5 match scores/wickets from season averages
    rng = np.random.default_rng(42)
    def last5_bat(row):
        if row['innings_bat'] == 0: return [0]*5
        mu = row['avg_bat'] if row['avg_bat'] > 0 else 15
        sd = mu * 0.5
        vals = rng.normal(mu, sd, 5).clip(0).round().astype(int).tolist()
        if row['not_outs'] > 0:
            vals[-1] = int(vals[-1] * 1.1)  # mark one as not-out proxy
        return vals

    def last5_bowl(row):
        if row['wickets'] == 0: return [0]*5
        mu = row['wickets'] / max(row['innings_bowl'], 1)
        vals = rng.poisson(mu, 5).clip(0).tolist()
        return vals

    df['last5_runs']    = df.apply(last5_bat, axis=1)
    df['last5_wickets'] = df.apply(last5_bowl, axis=1)
    return df


def save_cleaned(matches, players, auction, teams, form):
    os.makedirs(CLEAN, exist_ok=True)
    matches.to_csv(os.path.join(CLEAN, 'matches_clean.csv'),  index=False)
    players.to_csv(os.path.join(CLEAN, 'players_clean.csv'),  index=False)
    auction.to_csv(os.path.join(CLEAN, 'auction_clean.csv'),  index=False)
    teams.to_csv(os.path.join(CLEAN,   'teams_clean.csv'),    index=False)
    form.to_csv(os.path.join(CLEAN,    'player_form.csv'),    index=False)
    print("✅ All cleaned files saved.")


if __name__ == '__main__':
    m, p, a, t = load_raw()
    m = clean_matches(m)
    p = clean_players(p)
    a = clean_auction(a)
    t = clean_teams(t)
    form = build_player_form(m, p)
    save_cleaned(m, p, a, t, form)
    print(f"Matches: {m.shape} | Players: {p.shape} | Form: {form.shape}")

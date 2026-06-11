"""
PSL 2026 — Train All Models
  1. Win Probability Model   (binary classification)
  2. Score Prediction Model  (regression)
  3. Player Form             (rule-based, no training needed)
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd
import numpy as np
import pickle, warnings
warnings.filterwarnings('ignore')

from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold, KFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import (accuracy_score, f1_score, roc_auc_score,
                              mean_absolute_error, r2_score, mean_squared_error)
from xgboost import XGBClassifier, XGBRegressor

CLEAN   = os.path.join(os.path.dirname(__file__), '..', 'data', 'cleaned')
BACKEND = os.path.dirname(__file__)
REPORTS = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'reports')
os.makedirs(REPORTS, exist_ok=True)


def pipe(clf): 
    return Pipeline([('imp', SimpleImputer(strategy='median')),
                     ('sc',  StandardScaler()), ('clf', clf)])


# ════════════════════════════════════════════════════════
# 1. WIN PROBABILITY MODEL
# ════════════════════════════════════════════════════════
def train_win_model():
    df = pd.read_csv(os.path.join(CLEAN, 'win_dataset.csv'))
    feat = [c for c in df.columns if c != 'batting_first_won']
    X, y = df[feat], df['batting_first_won']

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    models = {
        'Logistic Regression': pipe(LogisticRegression(max_iter=1000, class_weight='balanced', random_state=42)),
        'Random Forest':       pipe(RandomForestClassifier(n_estimators=200, max_depth=4, class_weight='balanced', random_state=42)),
        'XGBoost':             pipe(XGBClassifier(n_estimators=150, max_depth=3, learning_rate=0.1, eval_metric='logloss', verbosity=0, random_state=42)),
    }

    results, best_auc, best_pipe = [], 0, None
    for name, p_model in models.items():
        p_model.fit(X_tr, y_tr)
        yp  = p_model.predict(X_te)
        ypr = p_model.predict_proba(X_te)[:, 1]
        cv_f1 = cross_val_score(p_model, X, y, cv=cv, scoring='f1')
        auc = roc_auc_score(y_te, ypr)
        results.append({'model': name, 'accuracy': round(accuracy_score(y_te, yp), 4),
                        'f1': round(f1_score(y_te, yp, zero_division=0), 4),
                        'roc_auc': round(auc, 4),
                        'cv_f1': f"{cv_f1.mean():.3f}±{cv_f1.std():.3f}"})
        if auc > best_auc:
            best_auc, best_pipe, best_name = auc, p_model, name
        print(f"  [WIN] {name}: AUC={auc:.3f}")

    artifact = {'pipeline': best_pipe, 'features': feat,
                'model_name': best_name, 'type': 'win'}
    with open(os.path.join(BACKEND, 'win_model.pkl'), 'wb') as f:
        pickle.dump(artifact, f)
    pd.DataFrame(results).to_csv(os.path.join(REPORTS, 'win_model_comparison.csv'), index=False)
    print(f"  🏆 Best win model: {best_name} (AUC={best_auc:.3f})")
    return artifact


# ════════════════════════════════════════════════════════
# 2. SCORE PREDICTION MODEL
# ════════════════════════════════════════════════════════
def train_score_model():
    df = pd.read_csv(os.path.join(CLEAN, 'score_dataset.csv'))
    feat = [c for c in df.columns if c != 'final_score']
    X, y = df[feat], df['final_score']

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)
    cv = KFold(n_splits=5, shuffle=True, random_state=42)

    models = {
        'Ridge Regression':   pipe(Ridge(alpha=1.0)),
        'Random Forest':      pipe(RandomForestRegressor(n_estimators=200, max_depth=6, random_state=42)),
        'XGBoost':            pipe(XGBRegressor(n_estimators=150, max_depth=4, learning_rate=0.1, verbosity=0, random_state=42)),
    }

    results, best_r2, best_pipe = [], -999, None
    for name, p_model in models.items():
        p_model.fit(X_tr, y_tr)
        yp = p_model.predict(X_te)
        r2  = r2_score(y_te, yp)
        mae = mean_absolute_error(y_te, yp)
        rmse = np.sqrt(mean_squared_error(y_te, yp))
        cv_r2 = cross_val_score(p_model, X, y, cv=cv, scoring='r2')
        results.append({'model': name, 'r2': round(r2, 4), 'mae': round(mae, 2),
                        'rmse': round(rmse, 2), 'cv_r2': f"{cv_r2.mean():.3f}±{cv_r2.std():.3f}"})
        if r2 > best_r2:
            best_r2, best_pipe, best_name = r2, p_model, name
        print(f"  [SCORE] {name}: R²={r2:.3f} MAE={mae:.1f}")

    artifact = {'pipeline': best_pipe, 'features': feat,
                'model_name': best_name, 'type': 'score'}
    with open(os.path.join(BACKEND, 'score_model.pkl'), 'wb') as f:
        pickle.dump(artifact, f)
    pd.DataFrame(results).to_csv(os.path.join(REPORTS, 'score_model_comparison.csv'), index=False)
    print(f"  🏆 Best score model: {best_name} (R²={best_r2:.3f})")
    return artifact


if __name__ == '__main__':
    print("\n🏏 Training PSL 2026 ML Models...\n")
    train_win_model()
    print()
    train_score_model()
    print("\n✅ All models saved.")

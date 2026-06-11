# 🏏 PSL 2026 Analytics — ML Project v2

Three AI-powered prediction tools for Pakistan Super League 2026.

## 🎯 Features
| Tool | Description | Model | Performance |
|------|-------------|-------|-------------|
| **Win Probability** | Select teams + toss + venue → win % | Random Forest | AUC = 0.964 |
| **Score Predictor** | Enter live match state → projected final score | XGBoost | R² = 0.965 |
| **Player Form** | Form rating + last 5 match trend for all 37 players | Rule-based | — |

## 🚀 Quick Start

```powershell
# 1. Install dependencies
pip install -r backend/requirements.txt

# 2. Run data pipeline (first time only)
python cleaning/data_cleaning.py
python cleaning/feature_engineering.py
python backend/train_models.py

# 3. Start API
python backend/app.py

# 4. Open frontend
# Double-click frontend/index.html  OR  open in browser
```

## 📡 API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Status + model names |
| GET | /teams | All PSL 2026 teams |
| GET | /venues | All venues |
| GET | /players?team=X | Players + form data |
| POST | /predict/win | Win probability |
| POST | /predict/score | Score projection |

## 📁 Project Structure
```
├── backend/      app.py, train_models.py, win_model.pkl, score_model.pkl
├── cleaning/     data_cleaning.py, feature_engineering.py
├── frontend/     index.html, style.css, script.js
├── notebooks/    eda.ipynb, preprocessing.ipynb, model_training.ipynb
├── data/raw/     4 PSL 2026 CSV files
├── data/cleaned/ 6 processed datasets
└── outputs/      12 graphs, model comparison reports
```

import os

import pickle

import numpy as np

import pandas as pd

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

from sklearn.model_selection import train_test_split

from sklearn.preprocessing import StandardScaler

MODEL_DIR = os.path.dirname(os.path.abspath(__file__))

CLASSIFIER_PATH = os.path.join(MODEL_DIR, "gsi_classifier.pkl")

REGRESSOR_PATH = os.path.join(MODEL_DIR, "gsi_regressor.pkl")

SCALER_PATH = os.path.join(MODEL_DIR, "gsi_scaler.pkl")

INDUSTRY_MAP = {
    "Agriculture": 0,
    "Manufacturing": 1,
    "Energy": 2,
    "Technology": 3,
    "Services": 4,
    "Retail": 5,
}


def generate_synthetic_data(n_samples=1000):
    np.random.seed(42)
    financial_stability = np.random.uniform(30, 95, n_samples)
    climate_resilience = np.random.uniform(25, 95, n_samples)
    sustainability_perf = np.random.uniform(20, 95, n_samples)
    industry_type = np.random.choice([0, 1, 2, 3, 4, 5], n_samples)
    annual_revenue = np.random.exponential(scale=10.0, size=n_samples) + 0.5
    annual_revenue = np.clip(annual_revenue, 0.5, 100.0)
    base_emissions = {0: 120, 1: 250, 2: 450, 3: 15, 4: 10, 5: 35}
    emissions = np.array(
        [
            base_emissions[ind] * (1 - 0.005 * sustainability_perf[i])
            for i, ind in enumerate(industry_type)
        ]
    )
    emissions += np.random.normal(0, 15, n_samples)
    emissions = np.clip(emissions, 1, 1000)
    gsi_score = (
        0.40 * financial_stability
        + 0.30 * climate_resilience
        + 0.30 * sustainability_perf
    )
    approval_logits = (
        (financial_stability - 55) / 10.0 + (gsi_score - 60) / 8.0 - (emissions / 300.0)
    )
    approval_prob = 1.0 / (1.0 + np.exp(-approval_logits))
    approved = (np.random.rand(n_samples) < approval_prob).astype(int)
    interest_rate = (
        11.5
        - (0.04 * financial_stability)
        - (0.02 * climate_resilience)
        - (0.025 * sustainability_perf)
        + (emissions / 400.0)
    )
    interest_rate += np.random.normal(0, 0.25, n_samples)
    interest_rate = np.clip(interest_rate, 4.5, 15.0)
    df = pd.DataFrame(
        {
            "financial_stability": financial_stability,
            "climate_resilience": climate_resilience,
            "sustainability_performance": sustainability_perf,
            "industry_type": industry_type,
            "annual_revenue": annual_revenue,
            "carbon_emissions": emissions,
            "approved": approved,
            "interest_rate": interest_rate,
        }
    )
    return df


def train_models():
    print("ML: Generating synthetic data...")
    df = generate_synthetic_data(1200)
    X = df[
        [
            "financial_stability",
            "climate_resilience",
            "sustainability_performance",
            "industry_type",
            "annual_revenue",
            "carbon_emissions",
        ]
    ]
    y_class = df["approved"]
    y_reg = df["interest_rate"]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(
        X_scaled, y_class, test_size=0.2, random_state=42
    )
    clf = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=8)
    clf.fit(X_train_c, y_train_c)
    clf_score = clf.score(X_test_c, y_test_c)
    print(f"ML: Loan Approval Classifier accuracy: {clf_score:.2%}")
    X_train_r, X_test_r, y_train_r, y_test_r = train_test_split(
        X_scaled, y_reg, test_size=0.2, random_state=42
    )
    reg = RandomForestRegressor(n_estimators=100, random_state=42, max_depth=8)
    reg.fit(X_train_r, y_train_r)
    reg_score = reg.score(X_test_r, y_test_r)
    print(f"ML: Interest Rate Regressor R2 score: {reg_score:.2f}")
    with open(CLASSIFIER_PATH, "wb") as f:
        pickle.dump(clf, f)
    with open(REGRESSOR_PATH, "wb") as f:
        pickle.dump(reg, f)
    with open(SCALER_PATH, "wb") as f:
        pickle.dump(scaler, f)
    print("ML: Models trained and saved successfully.")


def load_models():
    if not (
        os.path.exists(CLASSIFIER_PATH)
        and os.path.exists(REGRESSOR_PATH)
        and os.path.exists(SCALER_PATH)
    ):
        train_models()
    with open(CLASSIFIER_PATH, "rb") as f:
        clf = pickle.load(f)
    with open(REGRESSOR_PATH, "rb") as f:
        reg = pickle.load(f)
    with open(SCALER_PATH, "rb") as f:
        scaler = pickle.load(f)
    return clf, reg, scaler


def predict_loan_decision(
    financial_stability,
    climate_resilience,
    sustainability_perf,
    industry,
    annual_revenue,
    carbon_emissions,
):
    clf, reg, scaler = load_models()
    ind_code = INDUSTRY_MAP.get(industry, 4)
    input_data = np.array(
        [
            [
                float(financial_stability),
                float(climate_resilience),
                float(sustainability_perf),
                int(ind_code),
                float(annual_revenue),
                float(carbon_emissions),
            ]
        ]
    )
    input_scaled = scaler.transform(input_data)
    prob = clf.predict_proba(input_scaled)[0][1]
    suggested_rate = reg.predict(input_scaled)[0]
    gsi = (
        0.40 * float(financial_stability)
        + 0.30 * float(climate_resilience)
        + 0.30 * float(sustainability_perf)
    )
    if gsi <= 40:
        risk_category = "High Risk"
    elif gsi <= 60:
        risk_category = "Moderate Risk"
    elif gsi <= 80:
        risk_category = "Stable"
    else:
        risk_category = "Green Secure"
    is_approved = prob >= 0.5 and gsi > 40
    gsi_multiplier = 0.5
    if risk_category == "Moderate Risk":
        gsi_multiplier = 1.0
    elif risk_category == "Stable":
        gsi_multiplier = 1.5
    elif risk_category == "Green Secure":
        gsi_multiplier = 2.0
    max_loan_amount = annual_revenue * 1000000 * 0.15 * gsi_multiplier
    max_loan_amount = round(max_loan_amount / 5000) * 5000
    return {
        "gsi_score": round(gsi, 1),
        "risk_category": risk_category,
        "approval_probability": round(prob * 100, 1),
        "approved": bool(is_approved),
        "suggested_rate": round(suggested_rate, 2),
        "max_loan_amount": int(max_loan_amount),
    }


if __name__ == "__main__":
    train_models()


# ============================================================
# CUSTOMER CHURN - BUSINESS SCENARIOS & CALIBRATION
# ============================================================

# 1. IMPORT LIBRARIES

import numpy as np
import pandas as pd

from pathlib import Path

from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold,
    cross_val_predict
)

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingClassifier

from sklearn.metrics import precision_recall_curve
from sklearn.calibration import calibration_curve


# ============================================================
# 2. PROJECT SETTINGS
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = ROOT / "data" / "raw" / "bank_churn.csv"
OUTPUT_DIR = ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42


# ============================================================
# 3. BUSINESS ASSUMPTIONS
# ============================================================

VALUE_SAVED = 400
COST_CONTACT = 25
SAVE_RATE = 0.25

# These are assumptions, not actual company financial data.


# ============================================================
# 4. LOAD AND PREPARE DATA
# ============================================================

raw = pd.read_csv(DATA_PATH)

y = raw["Exited"].astype(int)

X = raw.drop(
    columns=["RowNumber", "CustomerId", "Surname", "Exited"]
).copy()


# ============================================================
# 5. FEATURE ENGINEERING
# ============================================================

X["HasZeroBalance"] = (X["Balance"] == 0).astype(int)

X["BalanceToSalary"] = (
    X["Balance"] /
    X["EstimatedSalary"].replace(0, np.nan)
)

X["AgeBand"] = pd.cut(
    X["Age"],
    bins=[0, 29, 39, 49, 59, 120],
    labels=["<30", "30-39", "40-49", "50-59", "60+"]
).astype(str)

X["ProductsGroup"] = (
    X["NumOfProducts"]
    .clip(upper=3)
    .astype(str)
    .replace({"3": "3+"})
)

X["TenureYoungAccount"] = (
    X["Tenure"] <= 1
).astype(int)


# ============================================================
# 6. TRAIN / TEST SPLIT
# ============================================================

X_tr, X_te, y_tr, y_te = train_test_split(
    X,
    y,
    test_size=0.20,
    stratify=y,
    random_state=SEED
)


# ============================================================
# 7. PREPROCESSING
# ============================================================

num = X.select_dtypes(include=np.number).columns.tolist()

cat = X.select_dtypes(
    include=["object", "category"]
).columns.tolist()

preprocessor = ColumnTransformer([
    (
        "numeric",
        SimpleImputer(strategy="median"),
        num
    ),
    (
        "categorical",
        Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=False
            ))
        ]),
        cat
    )
])


# ============================================================
# 8. BUILD AND TRAIN MODEL
# ============================================================

model = Pipeline([
    ("preprocessor", preprocessor),
    (
        "classifier",
        HistGradientBoostingClassifier(
            max_depth=4,
            learning_rate=0.05,
            max_iter=300,
            class_weight="balanced",
            random_state=SEED
        )
    )
])


# ============================================================
# 9. SELECT THRESHOLD USING TRAINING DATA
# ============================================================

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=SEED
)

oof_prob = cross_val_predict(
    model,
    X_tr,
    y_tr,
    cv=cv,
    method="predict_proba"
)[:, 1]

precision, recall, thresholds = precision_recall_curve(
    y_tr,
    oof_prob
)

f1_scores = (
    2 * precision[:-1] * recall[:-1]
    / (precision[:-1] + recall[:-1] + 1e-9)
)

selected_threshold = float(
    thresholds[np.argmax(f1_scores)]
)

model.fit(X_tr, y_tr)

p = model.predict_proba(X_te)[:, 1]

actual = y_te.to_numpy()

print("\nSELECTED MODEL: HistGradientBoosting")
print("Selected threshold:", round(selected_threshold, 3))


# ============================================================
# 10. COST-BASED NET BENEFIT
# ============================================================

def net_benefit(
    threshold,
    value_saved,
    contact_cost,
    save_rate
):

    contacted = p >= threshold

    actual_churners_contacted = (
        contacted & (actual == 1)
    ).sum()

    total_contacted = contacted.sum()

    expected_saves = (
        actual_churners_contacted * save_rate
    )

    expected_value = expected_saves * value_saved

    contact_expense = total_contacted * contact_cost

    return expected_value - contact_expense


# Test different thresholds
thresholds_to_test = np.linspace(0.05, 0.95, 91)

baseline_results = [
    net_benefit(
        threshold,
        VALUE_SAVED,
        COST_CONTACT,
        SAVE_RATE
    )
    for threshold in thresholds_to_test
]

best_index = int(np.argmax(baseline_results))

scenario_threshold = float(
    thresholds_to_test[best_index]
)

scenario_benefit = float(
    baseline_results[best_index]
)

print("\nCOST-BASED SCENARIO")
print("Best scenario threshold:", round(scenario_threshold, 2))
print("Estimated net benefit:", round(scenario_benefit, 2))

print("\nNOTE: This is an assumption-based scenario,")
print("not actual or guaranteed business savings.")


# ============================================================
# 11. SENSITIVITY ANALYSIS
# ============================================================

scenarios = [
    {
        "scenario": "Conservative",
        "value_saved": 300,
        "contact_cost": 35,
        "save_rate": 0.15
    },
    {
        "scenario": "Base",
        "value_saved": 400,
        "contact_cost": 25,
        "save_rate": 0.25
    },
    {
        "scenario": "Optimistic",
        "value_saved": 500,
        "contact_cost": 15,
        "save_rate": 0.35
    }
]

sensitivity_rows = []

for scenario in scenarios:

    results = [
        net_benefit(
            threshold,
            scenario["value_saved"],
            scenario["contact_cost"],
            scenario["save_rate"]
        )
        for threshold in thresholds_to_test
    ]

    best_idx = int(np.argmax(results))

    sensitivity_rows.append({
        "scenario": scenario["scenario"],
        "value_saved_assumption": scenario["value_saved"],
        "contact_cost_assumption": scenario["contact_cost"],
        "save_rate_assumption": scenario["save_rate"],
        "best_threshold": round(
            thresholds_to_test[best_idx], 2
        ),
        "estimated_net_benefit": round(
            results[best_idx], 2
        )
    })


sensitivity = pd.DataFrame(sensitivity_rows)

sensitivity.to_csv(
    OUTPUT_DIR / "business_sensitivity.csv",
    index=False
)

print("\nBUSINESS SENSITIVITY ANALYSIS")
print(sensitivity.to_string(index=False))


# ============================================================
# 12. CALIBRATION ANALYSIS
# ============================================================

fraction_positive, mean_predicted = calibration_curve(
    actual,
    p,
    n_bins=10,
    strategy="quantile"
)

calibration = pd.DataFrame({
    "mean_predicted_probability": mean_predicted,
    "observed_churn_rate": fraction_positive
}).round(3)

calibration.to_csv(
    OUTPUT_DIR / "calibration_results.csv",
    index=False
)

print("\nCALIBRATION RESULTS")
print(calibration.to_string(index=False))


# ============================================================
# 13. FINAL OUTPUT
# ============================================================

print("\n===================================")
print("BUSINESS EVALUATION COMPLETED")
print("===================================")

print("\nGenerated files:")
print("- business_sensitivity.csv")
print("- calibration_results.csv")

print("\nOutput folder:", OUTPUT_DIR)

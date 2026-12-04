
# ============================================================
# CUSTOMER CHURN PREDICTION & RETENTION INTELLIGENCE
# Main Machine Learning Pipeline
# ============================================================

# 1. IMPORT LIBRARIES

from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold,
    cross_validate,
    cross_val_predict
)

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.dummy import DummyClassifier

from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    precision_recall_curve
)

from sklearn.inspection import permutation_importance


# 2. PROJECT SETTINGS

SEED = 42
TEST_SIZE = 0.20

ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = ROOT / "data" / "raw" / "bank_churn.csv"
OUTPUT_DIR = ROOT / "data" / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 3. LOAD AND PREPARE DATA

raw = pd.read_csv(DATA_PATH)

assert raw["CustomerId"].is_unique, "Duplicate CustomerId found."

customer_ids = raw["CustomerId"]

y = raw["Exited"].astype(int)

X = raw.drop(
    columns=["RowNumber", "CustomerId", "Surname", "Exited"]
).copy()

print("Dataset loaded:", X.shape)


# 4. FEATURE ENGINEERING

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

print("Feature engineering completed.")


# 5. TRAIN-TEST SPLIT

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=TEST_SIZE,
    stratify=y,
    random_state=SEED
)


# 6. PREPROCESSING AND MODEL DEFINITIONS

numeric_features = X_train.select_dtypes(
    include="number"
).columns.tolist()

categorical_features = X_train.select_dtypes(
    exclude="number"
).columns.tolist()


def create_preprocessor(scale=False):

    numeric_steps = [
        ("imputer", SimpleImputer(strategy="median"))
    ]

    if scale:
        numeric_steps.append(
            ("scaler", StandardScaler())
        )

    numeric_pipeline = Pipeline(numeric_steps)

    return ColumnTransformer([
        ("numeric", numeric_pipeline, numeric_features),
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            categorical_features
        )
    ])


models = {

    "Baseline": Pipeline([
        ("preprocessor", create_preprocessor()),
        ("model", DummyClassifier(strategy="prior"))
    ]),

    "Logistic Regression": Pipeline([
        ("preprocessor", create_preprocessor(scale=True)),
        (
            "model",
            LogisticRegression(
                max_iter=2000,
                class_weight="balanced"
            )
        )
    ]),

    "Random Forest": Pipeline([
        ("preprocessor", create_preprocessor()),
        (
            "model",
            RandomForestClassifier(
                n_estimators=300,
                min_samples_leaf=5,
                class_weight="balanced",
                n_jobs=-1,
                random_state=SEED
            )
        )
    ]),

    "HistGradientBoosting": Pipeline([
        ("preprocessor", create_preprocessor()),
        (
            "model",
            HistGradientBoostingClassifier(
                max_depth=4,
                learning_rate=0.05,
                max_iter=300,
                class_weight="balanced",
                random_state=SEED
            )
        )
    ])
}


# 7. CROSS-VALIDATION MODEL COMPARISON

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=SEED
)

comparison_rows = []

for name, model in models.items():

    scores = cross_validate(
        model,
        X_train,
        y_train,
        cv=cv,
        scoring=[
            "roc_auc",
            "average_precision",
            "recall",
            "precision"
        ]
    )

    comparison_rows.append({
        "model": name,
        "roc_auc": scores["test_roc_auc"].mean(),
        "average_precision": scores["test_average_precision"].mean(),
        "recall": scores["test_recall"].mean(),
        "precision": scores["test_precision"].mean(),
        "pr_auc_std": scores["test_average_precision"].std()
    })


comparison = pd.DataFrame(comparison_rows)

comparison.to_csv(
    OUTPUT_DIR / "model_comparison.csv",
    index=False
)

print("\nMODEL COMPARISON")
print(comparison.round(3))


# 8. SELECT BEST MODEL

eligible_models = comparison[
    comparison["model"] != "Baseline"
]

best_name = eligible_models.loc[
    eligible_models["average_precision"].idxmax(),
    "model"
]

best_model = models[best_name]

print("\nSelected model:", best_name)


# 9. TRAIN-ONLY OUT-OF-FOLD PREDICTIONS AND THRESHOLD

oof_probabilities = cross_val_predict(
    best_model,
    X_train,
    y_train,
    cv=cv,
    method="predict_proba"
)[:, 1]

precision_values, recall_values, thresholds = (
    precision_recall_curve(y_train, oof_probabilities)
)

f1_values = (
    2 * precision_values[:-1] * recall_values[:-1]
    / (precision_values[:-1] + recall_values[:-1] + 1e-9)
)

best_threshold = float(thresholds[np.argmax(f1_values)])

print("Selected threshold:", round(best_threshold, 3))


# 10. FINAL MODEL FIT AND HOLDOUT EVALUATION

best_model.fit(X_train, y_train)

test_probabilities = best_model.predict_proba(X_test)[:, 1]

test_predictions = (
    test_probabilities >= best_threshold
).astype(int)

roc_auc = roc_auc_score(y_test, test_probabilities)
pr_auc = average_precision_score(y_test, test_probabilities)
precision = precision_score(y_test, test_predictions, zero_division=0)
recall = recall_score(y_test, test_predictions, zero_division=0)
f1 = f1_score(y_test, test_predictions, zero_division=0)
base_rate = y_test.mean()

print("\nHOLDOUT MODEL PERFORMANCE")
print("ROC-AUC:", round(roc_auc, 3))
print("PR-AUC:", round(pr_auc, 3))
print("Precision:", round(precision, 3))
print("Recall:", round(recall, 3))
print("F1-score:", round(f1, 3))
print("Base rate:", round(base_rate, 3))

print("\nCONFUSION MATRIX")
print(confusion_matrix(y_test, test_predictions))


# 11. EXPORT HOLDOUT METRICS

holdout_metrics = pd.DataFrame({
    "metric": [
        "ROC-AUC",
        "PR-AUC",
        "Precision",
        "Recall",
        "F1-score",
        "Base rate (test)",
        "Threshold"
    ],
    "value": [
        roc_auc,
        pr_auc,
        precision,
        recall,
        f1,
        base_rate,
        best_threshold
    ]
})

holdout_metrics["best_model"] = best_name

holdout_metrics.to_csv(
    OUTPUT_DIR / "holdout_metrics.csv",
    index=False
)


# 12. PERMUTATION FEATURE IMPORTANCE

importance_result = permutation_importance(
    best_model,
    X_test,
    y_test,
    scoring="average_precision",
    n_repeats=10,
    random_state=SEED
)

importance_df = pd.DataFrame({
    "feature": X_test.columns,
    "importance": importance_result.importances_mean
}).sort_values(
    "importance",
    ascending=False
)

importance_df.to_csv(
    OUTPUT_DIR / "permutation_importance.csv",
    index=False
)

print("\nTOP 10 IMPORTANT FEATURES")
print(importance_df.head(10))


# 13. LIFT AND GAIN TABLE

lift_data = pd.DataFrame({
    "probability": test_probabilities,
    "actual": y_test.to_numpy()
}).sort_values(
    "probability",
    ascending=False
).reset_index(drop=True)

lift_data["decile"] = pd.qcut(
    lift_data.index,
    q=10,
    labels=False
) + 1

lift_table = (
    lift_data.groupby("decile")
    .agg(
        customers=("actual", "size"),
        churners=("actual", "sum")
    )
    .reset_index()
)

lift_table["cum_gain"] = (
    lift_table["churners"].cumsum()
    / lift_table["churners"].sum()
)

lift_table["lift"] = (
    (lift_table["churners"] / lift_table["customers"])
    / base_rate
)

lift_table["random_gain"] = (
    lift_table["customers"].cumsum()
    / lift_table["customers"].sum()
)

lift_table.to_csv(
    OUTPUT_DIR / "lift_table.csv",
    index=False
)

print("\nLIFT TABLE")
print(lift_table.round(3))


# 14. SCORE ALL CUSTOMERS

train_scored = X_train.copy()

train_scored["churn_probability"] = oof_probabilities
train_scored["actual_churn"] = y_train
train_scored["split"] = "train (out-of-fold)"

test_scored = X_test.copy()

test_scored["churn_probability"] = test_probabilities
test_scored["actual_churn"] = y_test
test_scored["split"] = "test (holdout)"

scored = pd.concat([
    train_scored,
    test_scored
])

scored["CustomerId"] = customer_ids.loc[scored.index]

scored["predicted_churn"] = (
    scored["churn_probability"] >= best_threshold
).astype(int)

scored["risk_band"] = pd.cut(
    scored["churn_probability"],
    bins=[-0.01, 0.3, 0.6, 1.0],
    labels=["Low", "Medium", "High"]
)

scored = scored.sort_index()

scored.to_csv(
    OUTPUT_DIR / "scored_customers.csv",
    index=False
)


# 15. FINAL SUMMARY

print("\n===================================")
print("FINAL PIPELINE COMPLETED")
print("===================================")

print("Best model:", best_name)
print("Customers scored:", len(scored))
print("Threshold:", round(best_threshold, 3))
print("Output folder:", OUTPUT_DIR)

print("\nGenerated files:")

for file in OUTPUT_DIR.glob("*.csv"):
    print("-", file.name)

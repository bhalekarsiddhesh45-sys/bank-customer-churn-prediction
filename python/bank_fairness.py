
# ============================================================
# CUSTOMER CHURN - FAIRNESS ANALYSIS
# ============================================================

# 1. IMPORT LIBRARIES

import numpy as np
import pandas as pd

from pathlib import Path

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingClassifier

from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    precision_score,
    recall_score,
    precision_recall_curve
)


# ============================================================
# 2. PROJECT PATHS AND SETTINGS
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = ROOT / "data" / "raw" / "bank_churn.csv"
OUTPUT_DIR = ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
TEST_SIZE = 0.20


# ============================================================
# 3. LOAD AND PREPARE DATA
# ============================================================

raw = pd.read_csv(DATA_PATH)

y = raw["Exited"].astype(int)

X = raw.drop(
    columns=["RowNumber", "CustomerId", "Surname", "Exited"]
).copy()


# ============================================================
# 4. FEATURE ENGINEERING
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
# 5. TRAIN / TEST SPLIT
# ============================================================

X_tr, X_te, y_tr, y_te = train_test_split(
    X,
    y,
    test_size=TEST_SIZE,
    stratify=y,
    random_state=SEED
)


# ============================================================
# 6. FEATURE COLUMNS
# ============================================================

num = X.select_dtypes(include=np.number).columns.tolist()

cat = X.select_dtypes(
    include=["object", "category"]
).columns.tolist()


# ============================================================
# 7. MODEL PIPELINE
# ============================================================

def build_model(numeric_cols, categorical_cols):

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median"))
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False
        ))
    ])

    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipeline, numeric_cols),
        ("categorical", categorical_pipeline, categorical_cols)
    ])

    model = HistGradientBoostingClassifier(
        max_depth=4,
        learning_rate=0.05,
        max_iter=300,
        class_weight="balanced",
        random_state=SEED
    )

    return Pipeline([
        ("preprocessor", preprocessor),
        ("model", model)
    ])


# ============================================================
# 8. THRESHOLD SELECTION
# ============================================================

def select_threshold(model, X_train, y_train):

    cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=SEED
    )

    oof_probabilities = cross_val_predict(
        model,
        X_train,
        y_train,
        cv=cv,
        method="predict_proba"
    )[:, 1]

    precision, recall, thresholds = precision_recall_curve(
        y_train,
        oof_probabilities
    )

    f1_scores = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-9)
    )

    return float(thresholds[np.argmax(f1_scores)])


# ============================================================
# 9. TRAIN FINAL MODEL
# ============================================================

model = build_model(num, cat)

threshold = select_threshold(model, X_tr, y_tr)

model.fit(X_tr, y_tr)

probabilities = model.predict_proba(X_te)[:, 1]

predictions = (
    probabilities >= threshold
).astype(int)

print("\nSELECTED MODEL: HistGradientBoosting")
print("Selected threshold:", round(threshold, 3))


# ============================================================
# 10. GROUP FAIRNESS REPORT
# ============================================================

def group_report(attribute):

    rows = []

    for level in sorted(X_te[attribute].dropna().unique(), key=str):

        mask = X_te[attribute].eq(level).to_numpy()

        actual = y_te.to_numpy()[mask]
        predicted = predictions[mask]
        probability = probabilities[mask]

        rows.append({
            "attribute": attribute,
            "group": level,
            "customers": int(mask.sum()),
            "actual_churn_rate": actual.mean(),
            "selection_rate": predicted.mean(),
            "recall": recall_score(
                actual, predicted, zero_division=0
            ),
            "precision": precision_score(
                actual, predicted, zero_division=0
            ),
            "roc_auc": (
                roc_auc_score(actual, probability)
                if len(np.unique(actual)) == 2
                else np.nan
            )
        })

    return pd.DataFrame(rows)


fairness = pd.concat([
    group_report("Gender"),
    group_report("Geography"),
    group_report("AgeBand")
], ignore_index=True)

fairness = fairness.round(3)

fairness_path = OUTPUT_DIR / "fairness_by_group.csv"
fairness.to_csv(fairness_path, index=False)

print("\nFAIRNESS BY GROUP")
print(fairness.to_string(index=False))


# ============================================================
# 11. FAIRNESS GAP SUMMARY
# ============================================================

gap_summary = (
    fairness.groupby("attribute")[
        ["selection_rate", "recall", "precision"]
    ]
    .agg(lambda values: values.max() - values.min())
    .round(3)
)

print("\nFAIRNESS GAP SUMMARY")
print(gap_summary)


# ============================================================
# 12. WITH / WITHOUT PROTECTED ATTRIBUTES
# ============================================================

def evaluate_variant(drop_columns):

    numeric_cols = [
        col for col in num if col not in drop_columns
    ]

    categorical_cols = [
        col for col in cat if col not in drop_columns
    ]

    X_train_variant = X_tr.drop(
        columns=drop_columns
    )

    X_test_variant = X_te.drop(
        columns=drop_columns
    )

    variant_model = build_model(
        numeric_cols,
        categorical_cols
    )

    variant_threshold = select_threshold(
        variant_model,
        X_train_variant,
        y_tr
    )

    variant_model.fit(X_train_variant, y_tr)

    variant_prob = variant_model.predict_proba(
        X_test_variant
    )[:, 1]

    variant_pred = (
        variant_prob >= variant_threshold
    ).astype(int)

    return {
        "removed_attributes": (
            ", ".join(drop_columns) if drop_columns else "None"
        ),
        "roc_auc": round(
            roc_auc_score(y_te, variant_prob), 3
        ),
        "pr_auc": round(
            average_precision_score(y_te, variant_prob), 3
        ),
        "recall": round(
            recall_score(y_te, variant_pred), 3
        ),
        "precision": round(
            precision_score(
                y_te, variant_pred, zero_division=0
            ), 3
        ),
        "threshold": round(variant_threshold, 3)
    }


comparison = pd.DataFrame([
    evaluate_variant([]),
    evaluate_variant(["Gender"]),
    evaluate_variant(["Gender", "Geography"])
])

comparison_path = (
    OUTPUT_DIR / "protected_attribute_comparison.csv"
)

comparison.to_csv(comparison_path, index=False)

print("\nPROTECTED ATTRIBUTE COMPARISON")
print(comparison.to_string(index=False))


# ============================================================
# 13. FINAL OUTPUT
# ============================================================

print("\n===================================")
print("FAIRNESS ANALYSIS COMPLETED")
print("===================================")

print("\nGenerated files:")

print("- fairness_by_group.csv")
print("- protected_attribute_comparison.csv")

print("\nOutput folder:", OUTPUT_DIR)

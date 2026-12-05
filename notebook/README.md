# Notebooks: Bank Customer Churn

Step-by-step notebooks for the bank churn project. Each one explains what it does and why, then runs the code. Run them **in order**, from this folder.

> **Data:** public bank-customer sample dataset (`Churn_Modelling`), widely considered simulated. It is not a real bank.
> **Reading the results:** everything here is an *association*, not a cause. `Balance` is money held, not bank revenue. Money figures in the scenario cells are **assumptions**, not measured results.

---

## Notebook order

| # | Notebook | What it does | Reads | Writes |
|---|---|---|---|---|
| 01 | `01_data_loading_and_cleaning.ipynb` | Checks missing values, hidden zeros, duplicates, churn rate, ranges, and the zero-balance group. Drops `RowNumber` and `Surname`. Ends with a cleaning decision log | `../data/raw/bank_churn.csv` | `../data/processed/bank_clean.csv` |
| 02 | `02_eda.ipynb` | Churn rate by group (always with counts), distributions, age pattern, country x activity heat-map, correlations | `bank_clean.csv` | `../images/eda_*.png` (4 charts) |
| 03 | `03_statistical_tests.ipynb` | Chi-square with Cramér's V, Mann-Whitney with effect size, confidence intervals for small groups, salary test | `bank_clean.csv` | none |
| 04 | `04_feature_engineering.ipynb` | Builds 5 features and tests whether each one helps (training data only) | `bank_clean.csv` | none (a keep/drop decision table to fill in) |
| 05 | `05_modeling.ipynb` | Leakage-safe split, 4 models with cross-validation, threshold from out-of-fold predictions, one holdout test, lift/gain, calibration, assumption-based cost scenario, exports | `../data/raw/bank_churn.csv` | `../data/processed/scored_customers.csv`, `lift_table.csv`, `model_comparison.csv`, `permutation_importance.csv`, `holdout_metrics.csv` |
| 06 | `06_fairness_and_explainability.ipynb` | Subgroup results by gender, country, and age band; with/without protected attributes; state-variable check; proxy check; feature importance; per-customer explanation | rebuilds the model from raw data (or reuses notebook 05's variables) | `../reports/fairness_by_group.csv`, `fairness_gaps.csv` |

**One-file alternative:** `../python/bank_churn_pipeline.py` reproduces notebooks 05 and 06 and writes every file above plus the fairness and scenario tables. Use the notebooks to learn and explain; use the script for a clean, repeatable run.

---

## Setup

```bash
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install pandas numpy matplotlib seaborn scikit-learn scipy jupyter
pip freeze > ../requirements.txt
jupyter lab
```
Optional: `pip install shap` (only for the optional SHAP cell in notebook 06).

**Expected folder layout**
```
bank-customer-churn/
├── data/raw/bank_churn.csv        <- put the dataset here
├── data/processed/                <- created by the notebooks
├── images/                        <- created by notebook 02
├── reports/                       <- created by notebook 06
├── notebooks/                     <- you are here
└── python/
```
All paths in the notebooks are relative (`../data/...`), so **start Jupyter from the `notebooks/` folder** (or open the notebook so its working directory is this folder).

---

## Rules the notebooks follow

1. **Split before learning anything.** Imputing, scaling, and encoding live inside a `Pipeline`, so test-set information never leaks into training.
2. **Choose models and the threshold from training data only** (cross-validation and out-of-fold predictions).
3. **Use the test set once**, at the end.
4. **Judge models with PR-AUC, recall, precision, and lift**, not accuracy. About 1 in 5 customers churn, so "nobody churns" is right about 4 times in 5 and catches no one.
5. **Show the count beside every rate.** Small groups give noisy numbers.
6. **Fixed seed** (`SEED = 42`), so reruns give the same numbers.

## Names that must match across notebooks, script, and Power BI

| Item | Value |
|---|---|
| Engineered columns | `HasZeroBalance`, `BalanceToSalary`, `AgeBand`, `ProductsGroup`, `TenureYoungAccount` |
| Age bands | `<30`, `30-39`, `40-49`, `50-59`, `60+` |
| Target | `Exited` (1 = left the bank) |
| Split variables | `X_tr, X_te, y_tr, y_te` (lowercase) |
| Split text in the scored file | `train (out-of-fold)` and `test (holdout)` |

If you rename or drop a feature in notebook 04, change it in 05 and 06, the script, and the Power BI queries, then rerun everything.

---

## Results (fill in from your own run; do not copy numbers from anywhere else)

| Item | Your value |
|---|---|
| Customers / churn rate | |
| "Nobody churns" accuracy | |
| Best model (cross-validated PR-AUC) | |
| Threshold and how it was chosen | out-of-fold training predictions |
| Holdout ROC-AUC / PR-AUC | |
| Holdout precision / recall (and base rate) | |
| Top 10% / 20% of customers reach what share of churners | |
| Fairness: largest selection-rate gap vs. base-rate gap | |
| With vs. without `Gender` / `Geography` | |
| Without activity and product variables | |

---

## Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `FileNotFoundError` for the CSV | Notebook started from the wrong folder | Start Jupyter inside `notebooks/` or fix the path at the top |
| `FileNotFoundError` for `bank_clean.csv` | Notebook 01 not run | Run 01 first |
| `NameError: y_tr` (or `X_te`, `p`) | Notebook 05's variables are missing, or the lowercase aliases weren't created | Run notebook 05 first; if you use your own copy with `Y_tr`/`Y_te`, add `y_tr, y_te = Y_tr, Y_te` after the split |
| `KeyError: 'ProductsGroup'` or `'TenureYoungAccount'` | Different column names in an older version | Use the names in the table above |
| Age band counts look off | Bin edges that include the upper edge (`[0, 30, 40, ...]`) mislabel ages 30, 40, ... | Use `[0, 29, 39, 49, 59, 120]` |
| "Baseline" precision warning | The baseline never predicts a churner | Harmless; it's expected |
| Notebook 05 or 06 is slow | Random forest and repeated cross-validation | Normal (about a minute or more); reduce `n_estimators` while testing |

---

## Limitations (also state these in the project README)

- Single snapshot: no dates, so no trend, drift, or time-based validation.
- No exit reasons, costs, or revenue: *why* customers leave, money saved, and the effect of any offer **cannot be calculated from this data**. A holdout A/B test would be needed.
- `IsActiveMember` and `NumOfProducts` may describe customers who are already leaving, so the model may be better at spotting late than early.
- Gender, geography, and age are sensitive attributes. The fairness notebook measures gaps and documents a decision; it does not prove the model is "fair", and it is not legal advice.
- Predicted probabilities are inflated by `class_weight="balanced"`. Use them for ranking unless you calibrate them.
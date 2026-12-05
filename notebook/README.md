# Python Model Comparison & Final Evaluation

## Customer Churn Prediction & Retention Intelligence

### 1. Objective

The objective of this notebook is to compare machine learning classification models, select the best-performing model and evaluate its ability to identify bank customers who are likely to leave.

The target variable is `Exited`:
- `0` – Customer retained
- `1` – Customer churned

The dataset contains 10,000 customer records, with an approximate churn rate of 20.4%.

### 2. Models Compared

Four models were evaluated using 5-fold Stratified Cross-Validation:

1. Baseline Classifier
2. Logistic Regression
3. Random Forest
4. HistGradientBoosting

**Model Comparison Results**

| Model | ROC-AUC | PR-AUC | Recall | Precision | PR-AUC Std |
|---|---:|---:|---:|---:|---:|
| Baseline | 0.500 | 0.204 | 0.000 | 0.000 | 0.000 |
| Logistic Regression | 0.843 | 0.649 | 0.746 | 0.466 | 0.020 |
| Random Forest | 0.858 | 0.679 | 0.707 | 0.518 | 0.022 |
| HistGradientBoosting | **0.863** | **0.699** | 0.730 | **0.521** | 0.024 |

### 3. Selected Model

**Selected Model: HistGradientBoosting**

HistGradientBoosting achieved the highest cross-validation PR-AUC of 0.699 among the tested machine learning models.

- Selected threshold: **0.615**
- Threshold selection method: Training out-of-fold predictions
- Cross-validation: 5-fold StratifiedKFold
- Random state: 42

PR-AUC was selected as the primary model-selection metric because the churn dataset is imbalanced.

### 4. Final Holdout Performance

The selected model was evaluated on a separate 20% holdout test dataset.

| Metric | Result |
|---|---:|
| ROC-AUC | **0.866** |
| PR-AUC | **0.714** |
| Precision | 0.600 |
| Recall | 0.649 |
| F1-score | 0.623 |
| Base Churn Rate | 0.204 |
| Decision Threshold | 0.615 |

**Interpretation:**

- ROC-AUC of 0.866 indicates good ranking ability.
- PR-AUC of 0.714 shows useful performance in identifying the minority churn class.
- Precision of 60% means 60% of customers flagged by the model actually churned.
- Recall of 64.9% means the model identified approximately 64.9% of actual churners.

### 5. Confusion Matrix

| Actual / Predicted | Not Churn | Churn |
|---|---:|---:|
| Not Churn | 1,417 | 176 |
| Churn | 143 | 264 |

**Results:**
- True Negative: 1,417
- False Positive: 176
- False Negative: 143
- True Positive: 264

The model correctly identified 264 customers who actually churned.

### 6. Top 10 Feature Importance

Permutation importance was used to understand which features contributed most to model performance.

| Rank | Feature | Importance |
|---:|---|---:|
| 1 | Age | 0.244586 |
| 2 | ProductsGroup | 0.209157 |
| 3 | NumOfProducts | 0.167404 |
| 4 | IsActiveMember | 0.095718 |
| 5 | Geography | 0.050265 |
| 6 | Balance | 0.041272 |
| 7 | Gender | 0.006993 |
| 8 | BalanceToSalary | 0.004699 |
| 9 | Tenure | 0.002883 |
| 10 | HasCrCard | 0.000653 |

**Key Findings:**

- Age was the most important feature.
- Number of products and product grouping were also influential.
- Customer activity and geography contributed to prediction performance.
- HasCrCard showed very low permutation importance.

These results indicate predictive usefulness, not proof of causation.

### 7. Lift and Gain Analysis

The holdout dataset contains 2,000 customers, divided into ten groups of 200 customers each, ranked by predicted churn probability.

| Decile | Customers | Churners | Cumulative Gain | Lift |
|---:|---:|---:|---:|---:|
| 1 | 200 | 166 | 0.408 | 4.079 |
| 2 | 200 | 88 | 0.624 | 2.162 |
| 3 | 200 | 50 | 0.747 | 1.229 |
| 4 | 200 | 36 | 0.835 | 0.885 |
| 5 | 200 | 23 | 0.892 | 0.565 |
| 6 | 200 | 16 | 0.931 | 0.393 |
| 7 | 200 | 9 | 0.953 | 0.221 |
| 8 | 200 | 10 | 0.978 | 0.246 |
| 9 | 200 | 5 | 0.990 | 0.123 |
| 10 | 200 | 4 | 1.000 | 0.098 |

**Business Interpretation:**

The highest-risk 10% of customers contained 166 of the 407 actual churners in the holdout dataset.

This represents approximately 40.8% of all actual churners.

The bank could use this ranking to prioritize customer retention campaigns.

### 8. Generated Output Files

The pipeline generated the following files:

**data/processed/**
- `Bank_churn_prediction.csv`
- `scored_customers.csv`
- `model_comparison.csv`
- `holdout_metrics.csv`
- `permutation_importance.csv`
- `lift_table.csv`

### 9. Tools and Technologies

- Python
- Pandas
- NumPy
- Scikit-learn
- Matplotlib
- Jupyter Notebook
- Machine Learning
- Classification Evaluation
- Cross-Validation
- Permutation Importance
- Lift and Gain Analysis

### 10. Final Conclusion

HistGradientBoosting was selected as the best-performing model based on cross-validation PR-AUC.

The final holdout evaluation achieved:
- ROC-AUC: 0.866
- PR-AUC: 0.714
- Precision: 60%
- Recall: 64.9%
- F1-score: 0.623

The lift analysis showed that the highest-risk 10% of customers contained approximately 40.8% of actual churners in the test dataset.

The model can support data-driven customer retention strategies by helping prioritize customers who may be at risk of leaving.

**Note:** The model predicts churn risk; it does not guarantee customer retention or actual financial savings. Feature importance does not establish causation.
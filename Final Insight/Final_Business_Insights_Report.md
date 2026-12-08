# Customer Churn Prediction & Retention Intelligence

*Revised Final Business Insights Report | Public bank customer churn sample | 10,000 records*

## Executive summary

**Selected model:** HistGradientBoosting. Re-running the supplied pipeline logic against the uploaded customer file produced holdout ROC-AUC **0.868**, PR-AUC **0.720**, precision **0.602**, recall **0.676** and F1 **0.637** at a training-selected threshold of **0.604**. The holdout contains 2,000 customers.

> The model is useful for ranking and prioritizing customers, but its scores should not be interpreted as calibrated individual churn probabilities. Group-level differences—especially across age bands—require review before operational use.

## 1. Objective and approach

The project analyzes a 10,000-record public bank customer dataset to identify churn patterns and assess whether machine learning can help prioritize customers for retention outreach. The workflow includes feature engineering, stratified train/test splitting, five-fold cross-validation, threshold selection using training-only out-of-fold predictions, holdout evaluation, permutation importance, fairness checks, calibration and assumption-based business sensitivity analysis.

## 2. Model performance and stability

| Measure | Result | Interpretation |
|---|---|---|
| Holdout ROC-AUC | 0.868 | Good separation of churners and non-churners in this holdout. |
| Holdout PR-AUC | 0.720 | Primary ranking metric for the imbalanced churn outcome; rerun on the uploaded file. |
| Precision / Recall | 0.602 / 0.676 | About 60.2% of flagged customers churned; 67.6% of actual churners were identified. |
| F1-score | 0.637 | Balance of precision and recall at the selected threshold. |
| Selected threshold | 0.604 | Selected using training-only out-of-fold predictions. |

**Model stability:** HistGradientBoosting (mean CV PR-AUC 0.699) exceeded Random Forest (0.679), but the 0.020 difference is smaller than the reported cross-validation standard deviations (approximately 0.022–0.024). The models therefore performed similarly; the evidence does not establish a clear HistGradientBoosting win.

*The original report's holdout metrics (PR-AUC 0.714, precision 0.600, recall 0.649 and threshold 0.615) differ slightly from this reproducible run. The revised values above are from the uploaded CSV and the supplied feature-engineering/model logic; keep one evaluation run's metrics together when publishing.*

## 3. What the model indicates

Permutation importance estimates how much holdout PR-AUC changes when one feature is shuffled. It measures predictive contribution, not causation or direction of effect.

| Feature | Permutation importance |
|---|---|
| Age | 0.249082 |
| ProductsGroup | 0.212916 |
| NumOfProducts | 0.169094 |
| IsActiveMember | 0.099769 |
| Geography | 0.052505 |
| Balance | 0.042478 |
| Gender | 0.010043 |
| BalanceToSalary | 0.008172 |
| EstimatedSalary | 0.005743 |
| Tenure | 0.003102 |
| HasCrCard (additional requested feature) | 0.000965 |

Gender's permutation importance is 0.010 in this rerun: much smaller than Age, ProductsGroup, NumOfProducts or IsActiveMember. This is consistent with limited predictive contribution from Gender, but low importance alone does not establish fairness.

## 4. Fairness by group

Selection rate is the share of customers predicted to churn at the selected threshold. The gaps below are max-minus-min across groups within each attribute.

| Attribute | Group | N | Actual churn | Selection rate | Recall | Precision |
|---|---|---|---|---|---|---|
| Gender | Female | 930 | 0.251 | 0.294 | 0.712 | 0.608 |
| Gender | Male | 1070 | 0.163 | 0.172 | 0.626 | 0.592 |
| Geography | France | 1021 | 0.171 | 0.170 | 0.583 | 0.586 |
| Geography | Germany | 504 | 0.300 | 0.389 | 0.801 | 0.617 |
| Geography | Spain | 475 | 0.171 | 0.183 | 0.642 | 0.598 |
| AgeBand | 30-39 | 860 | 0.107 | 0.078 | 0.359 | 0.493 |
| AgeBand | 40-49 | 539 | 0.317 | 0.442 | 0.772 | 0.555 |
| AgeBand | 50-59 | 170 | 0.576 | 0.647 | 0.867 | 0.773 |
| AgeBand | 60+ | 100 | 0.260 | 0.310 | 0.769 | 0.645 |
| AgeBand | <30 | 331 | 0.060 | 0.033 | 0.250 | 0.455 |

| Attribute | Selection-rate gap | Recall gap | Precision gap |
|---|---|---|---|
| AgeBand | 0.614 | 0.617 | 0.318 |
| Gender | 0.122 | 0.086 | 0.016 |
| Geography | 0.219 | 0.218 | 0.031 |

The age-band selection-rate gap (0.614 in the raw-feature rerun) is substantially larger than the gender gap (0.122) and geography gap (0.219). The under-30 group (331 customers) and 60+ group (100 customers) are smaller than the middle age bands, so their rates—especially subgroup recall—should be treated as noisier. The 50–59 band has the highest observed churn rate and selection rate.

## 5. Protected-attribute comparison and documented decision

| Variant | Holdout PR-AUC | Recall | Precision |
|---|---|---|---|
| All attributes | 0.720 | 0.676 | 0.602 |
| Drop Gender | 0.711 | 0.644 | 0.618 |
| Drop Gender + Geography | 0.677 | 0.577 | 0.592 |

In this rerun, dropping Gender reduces PR-AUC by 0.009 (0.720 to 0.711) and recall by 3.2 percentage points. Dropping Gender and Geography reduces PR-AUC by 0.043 and recall by 9.9 percentage points. This is directionally consistent with the documented finding that Gender contributes little while removing both attributes costs more predictive performance, although the exact earlier figures (0.714 to 0.712; 0.035 PR-AUC and six recall points) are not reproduced by the uploaded CSV/script run.

**Documented decision:** retain Gender and Geography in the analytical model for now, but do not treat this as a fairness approval. Gender has low permutation importance and can be excluded with a small performance cost; however, removing protected attributes alone does not remove proxy effects. Keep protected attributes available for fairness auditing, restrict their operational use pending governance review, and assess group outcomes before deployment. Age/AgeBand remains a material fairness concern and should be monitored rather than ignored.

## 6. Calibration

| Mean predicted probability | Observed churn rate |
|---|---|
| 0.575 | 0.225 |
| 0.927 | 0.850 |

> The scores rank customers reasonably well, but predicted values run higher than observed churn rates in these high-score bins. Do not present a model score as "the chance this customer leaves"; it is a ranking score, not a verified individual probability.

*The previously quoted calibration pairs (0.571 vs 0.25 and 0.929 vs 0.83) are close but not identical to this rerun (0.575 vs 0.225 and 0.927 vs 0.850).*

## 7. State-variable / early-warning check

| Model variant | Holdout PR-AUC | Recall | ROC-AUC |
|---|---|---|---|
| Full feature set | 0.720 | 0.676 | 0.868 |
| Without IsActiveMember, NumOfProducts, ProductsGroup | 0.501 | 0.580 | 0.773 |

The three state/engagement variables contribute about 0.482 combined permutation importance in the raw-feature rerun (IsActiveMember 0.100, NumOfProducts 0.169, ProductsGroup 0.213). Removing them together reduces PR-AUC by about 0.219 and recall by 9.6 percentage points. This indicates the model relies heavily on current engagement/product state; it is better described as a **late-warning / current-risk prioritization model** than a pure early-warning model.

## 8. Retention opportunity and business sensitivity

The top-decile capture metric in the original report was 40.8% (166 of 407 holdout churners). This supports prioritizing outreach by risk rank rather than contacting all customers equally; it does not prove that a campaign will prevent churn.

| Scenario | Value saved assumption | Contact cost assumption | Save-rate assumption | Estimated net benefit* |
|---|---|---|---|---|
| Conservative | 300 | 35 | 15% | 1,015 |
| Base | 400 | 25 | 25% | 16,300 |
| Optimistic | 500 | 15 | 35% | 48,800 |

*\*Assumption-based scenario estimates, not realized savings or observed bank outcomes. The supplied calculation evaluates the 2,000-customer holdout set. Therefore the Base net benefit of 16,300 is a **total for 2,000 holdout customers**, equivalent to 8,150 per 1,000 customers. The attached-file rerun gives 1,015 and 48,800 for Conservative and Optimistic; earlier project outputs quoted 945 and 48,935, so those two endpoints should be reconciled against the exact run/version before final external publication.*

## Recommended actions

| Priority | Suggested action | How to evaluate it |
|---|---|---|
| **High-risk customers** | Review the highest-risk segment and prioritize respectful retention outreach. | Track contact rate, response, retention and opt-out rates. |
| **Product patterns** | Review product fit, usage and service feedback for customers with relevant product patterns. | Compare engagement and retention by product group. |
| **Inactive customers** | Test re-engagement messages or service check-ins for inactive customers. | Run a controlled pilot with a suitable control group. |
| **Age and geography** | Investigate whether customer needs, service experience or product suitability differ across groups. | Monitor subgroup outcomes and fairness. |

## 9. Limitations and project status

- The data is a public sample and may not represent a real bank's current customers or operating conditions.
- Metrics are from one holdout evaluation; performance may change on new data or in production.
- Scores are not calibrated probabilities and should be used for ranking, not individual probability claims.
- Group disparities are present, particularly across age bands; subgroup estimates can be noisy.
- Permutation importance is not causation and does not show the direction of a relationship.
- Business sensitivity values depend on assumptions and are not realized savings.
- Actual Power BI dashboard screenshots and final dashboard measures remain pending and are not represented in this report.

## 10. Final conclusion

The project demonstrates an end-to-end churn analytics workflow, from customer data preparation and predictive modelling to fairness, calibration and business interpretation. The model provides useful customer ranking, but its reliance on current activity and product variables makes it more suitable for current-risk prioritization than early-warning detection. Before operational use, validate on current bank data, review age-related disparities, calibrate scores if probabilities are needed, and test retention actions through controlled experiments.

**Project checklist:**

- [x] Re-run fairness analysis
- [x] Re-run calibration
- [x] Re-run state-variable ablation
- [x] Add business sensitivity assumptions
- [ ] Add actual Power BI screenshots
- [ ] Validate on fresh/current data before operational use

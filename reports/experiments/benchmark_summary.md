# Model Experiment Log & Benchmarks

## Setup

- **Data:** PhiUSIIL Phishing URL Dataset, 235,795 URLs → 235,370 after removing duplicate URLs
- **Split:** stratified 80/20 → 188,296 train / 47,074 test
- **Features:** 16 lexical features extracted from the URL string (see README)
- **Scaling:** `StandardScaler` on numerical features, fitted on the training set only
- **Model selection:** 5-fold stratified cross-validation on the training set, metric: F1.
  The test set is used only once, for the final report.

## Run 2 — after fixes (current)

Changes compared to Run 1: duplicate URLs removed before the split, model selected by cross-validation instead of test-set ROC-AUC.

### Cross-validation (training set)

| Model | Hyperparameters | CV F1 (mean ± std) |
| :--- | :--- | :---: |
| Logistic Regression | `max_iter=1000` | 0.9373 ± 0.0012 |
| **Random Forest** | `n_estimators=100`, `max_depth=15` | **0.9586 ± 0.0007** |
| XGBoost | `n_estimators=100`, `max_depth=6`, `learning_rate=0.1` | 0.9584 ± 0.0009 |

### Test set

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | FP | FN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Baseline | 57.29% | 0.00% | 0.00% | 0.00% | 0.5000 | – | – |
| Logistic Regression | 94.66% | 97.46% | 89.84% | 93.50% | 0.9803 | – | – |
| **Random Forest** | 96.55% | 98.08% | 93.74% | 95.86% | 0.9875 | 368 | 1,258 |
| XGBoost | 96.51% | 97.66% | 94.08% | 95.83% | 0.9876 | 453 | 1,191 |

### Observations

- Random Forest and XGBoost are practically equal; the CV difference (0.0002) is smaller than the standard deviation.
  Random Forest was selected by the rule "highest mean CV F1". XGBoost is ~30x smaller on disk (200 KB vs 6.3 MB).
- Logistic Regression loses mainly on Recall (89.8%): it misses about 1 in 10 phishing URLs.
- Permutation importance (Random Forest): `is_https` > `url_length` > `qty_digits` > `qty_subdomains`.
- **Dataset bias:** 100% of legitimate URLs use HTTPS and none has a path after the domain.
  The model flags legitimate deep links such as `https://accounts.google.com/signin/v2/identifier` (score 93.3%)
  and `https://github.com/limpyf/phishing-url-detector` (99.9%). High test metrics therefore do not mean
  the model would perform equally well on real traffic.

## Run 1 — initial version (for reference)

Model chosen by ROC-AUC on the test set, duplicates not removed. XGBoost: accuracy 96.38%, F1 95.69%, ROC-AUC 0.9867.
These numbers are slightly optimistic because the test set was used for model selection.

## Next steps

- Add legitimate URLs with paths (internal pages of popular domains) to reduce the bias
- Evaluate on an independent dataset (e.g. recent PhishTank / OpenPhish URLs + Tranco top sites)
- Add character n-gram features (TF-IDF) and compare with handcrafted features

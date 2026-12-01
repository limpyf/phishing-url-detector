# 🛡️ Phishing URL Detector

Machine-learning classifier that flags phishing URLs using only the URL string (16 handcrafted lexical features), trained on the PhiUSIIL dataset. Team project at Collegium Da Vinci, Poznań.

**Authors:** Maksim Koval, Denys Burka

---

## 💼 Business Impact & Motivation

Phishing is one of the most common initial access vectors in security incidents.

### Why Lexical Phishing Detection Matters:
* **Zero-Day Protection:** Traditional systems rely on static blacklists (e.g., Google Safe Browsing, PhishTank). While effective for known threats, they are blind to newly registered domain names. Machine learning detects structural and lexical patterns, identifying suspicious URLs *before* they are reported.
* **Privacy-First Design:** By classifying URLs strictly based on their text string, this system does not require fetching the target website's content. This prevents leaking user browsing details, reduces network overhead, and prevents local execution of malicious scripts during inspection.
* **Low Latency:** The models are small (XGBoost ~200 KB) and a prediction needs only string operations, so the approach could be used as one signal in a proxy, mail filter or browser extension.

### Key Limitations:
* **Link Shorteners:** Lexical detectors cannot identify the destination of obfuscated links (e.g., `bit.ly/xxxx`). In production, this detector should be combined with a recursive redirect resolver.
* **Adversarial Evasion:** Attackers can change URL structure to bypass lexical filters. In practice this classifier should be combined with domain reputation (WHOIS age, threat intel feeds) and page content analysis.
* **Dataset bias:** In PhiUSIIL, legitimate URLs are homepages only: **100%** of them use HTTPS and **0%** contain a path after the domain (median length 27 chars). Among phishing URLs, only 49% use HTTPS and 28% contain a path (median 34, mean 46 chars). The model can therefore learn shortcuts such as "HTTP → phishing" or "long URL with a path → phishing" and flags legitimate deep links (see [Known false positives](#-known-false-positives)). The metrics below describe performance on this dataset, not on real-world traffic.

---

## 📊 Dataset Overview

This system is trained on the **PhiUSIIL Phishing URL Dataset** (UCI Machine Learning Repository).
* **Total Samples:** 235,795 URLs (235,370 after removing duplicate URLs)
* **Class Balance:** 134,850 Legitimate URLs (57.19%) vs. 100,945 Phishing URLs (42.81%)
* **Label Encoding:** Legitimate = `0`, Phishing = `1` (labels are inverted in preprocessing from the raw dataset to match standard threat detection conventions).

* **Download:** [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset)

See [DATASET_DESCRIPTION.md](docs/DATASET_DESCRIPTION.md) for details on target label alignment and attributes.

---

## 🏗️ Pipeline Architecture

```mermaid
flowchart LR
    A[Raw CSV<br/>data/raw] --> B[Cleaning<br/>dedup URLs, invert labels]
    B --> C[Feature extraction<br/>16 features]
    C --> D[Stratified split<br/>80/20]
    D --> E[StandardScaler<br/>fit on train]
    E --> F[4 models<br/>5-fold CV on train]
    F --> G[Best model<br/>by CV F1]
    G --> H[Evaluation<br/>on test set]
    G --> I[Prediction CLI]
```

1. **Ingestion & cleaning:** Loading the raw CSV from `data/raw/`, removing missing values and duplicate URLs (so the same URL cannot appear in both train and test).
2. **Feature Extraction:** Handcrafting a 16-dimensional feature vector from the URL.
3. **Preprocessing:** Scaling numerical variables using a fitted `StandardScaler` saved to `models/scaler.joblib`.
4. **Training:** Training and saving four classifiers (Baseline, Logistic Regression, Random Forest, XGBoost) to `models/`.
5. **Model selection:** Choosing the best model by 5-fold cross-validation F1 on the **training set only** and saving it as `models/best_model.joblib`.
6. **Evaluation:** Confusion matrices, ROC/PR curves and a benchmark table on the held-out test set.
7. **Prediction CLI:** Running live predictions via terminal.

---

## 🛠️ Handcrafted Feature Engineering

A raw URL string is converted into a 16-dimensional vector consisting of:

| Feature Name | Type | Description |
| :--- | :--- | :--- |
| `url_length` | Numerical | Total number of characters in the URL string |
| `qty_digits` | Numerical | Total count of numerical digits `[0-9]` |
| `qty_dots` | Numerical | Total count of dots `.` (indicates subdomain abuse) |
| `qty_hyphens` | Numerical | Total count of hyphens `-` (mimics legitimate domain brands) |
| `is_https` | Binary | `1` if protocol is HTTPS (case-insensitive), `0` otherwise |
| `is_ip` | Binary | `1` if hostname is an IPv4 or IPv6 address, `0` otherwise |
| `qty_subdomains` | Numerical | Count of subdomains in hostname (excludes top-level and main domain) |
| `qty_special_chars` | Numerical | Sum of special characters commonly used in queries: `@`, `?`, `=`, `&`, and `%` |
| `keyword_[x]` | Binary | `1` if keyword `x` is present in URL string (keywords: `login`, `verify`, `secure`, `update`, `account`, `password`, `banking`, `confirm`) |

---

## 🧪 Model Training & Experiments

We train four classifiers. The model used for predictions is chosen by cross-validation on the training set; the test set is used only for the final report.

### Model selection (5-fold cross-validation on the training set, F1)

| Model | CV F1 (mean ± std) |
| :--- | :---: |
| Logistic Regression | 0.9373 ± 0.0012 |
| **Random Forest** | **0.9586 ± 0.0007** ← selected |
| XGBoost | 0.9584 ± 0.0009 |

### Final results on the held-out test set (20%, 47,074 URLs)

| Model | Accuracy | Precision | Recall | F1 Score | ROC-AUC | Size on Disk |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Baseline (most frequent) | 57.29% | 0.00% | 0.00% | 0.00% | 0.5000 | 1 KB |
| Logistic Regression | 94.66% | 97.46% | 89.84% | 93.50% | 0.9803 | 1.5 KB |
| **Random Forest** | **96.55%** | **98.08%** | 93.74% | **95.86%** | 0.9875 | 6.3 MB |
| XGBoost | 96.51% | 97.66% | **94.08%** | 95.83% | **0.9876** | 200 KB |

Random Forest and XGBoost are practically equal (the difference is within CV noise). XGBoost is ~30x smaller, so it would be the better choice where model size matters.

For detailed training parameters and logs, read [benchmark_summary.md](reports/experiments/benchmark_summary.md).

---

## 📈 Evaluation & Performance

All evaluation visuals are programmatically updated inside `assets/plots/` on every execution of `main.py --evaluate`.

### 1. Performance Summary
Tree-based models outperform Logistic Regression mainly on Recall (93.7–94.1% vs 89.8%).

![Model Comparison](assets/plots/model_comparison.png)

### 2. ROC and Precision-Recall Curves
Random Forest reaches ROC-AUC 0.9875 and Average Precision 0.9882 on the test set.

| ROC Curves | Precision-Recall Curves |
| :---: | :---: |
| ![ROC Curve](assets/plots/roc_curve_comparison.png) | ![PR Curve](assets/plots/precision_recall_curve.png) |

### 3. Confusion Matrix (selected Random Forest model)
Out of 47,074 test URLs the model produces **368 false positives** (1.36% of legitimate URLs flagged) and **1,258 false negatives** (6.3% of phishing URLs missed).

![Random Forest CM](assets/plots/confusion_matrix_random_forest.png)

---

## 🔍 Explainability & Interpretability

To prevent "black box" machine learning models in security systems, we calculate **Permutation Importance** on the test set. Shuffling features 5 times reveals how critical each indicator is to the model's F1 score.

![Permutation Importance](assets/plots/permutation_importance_comparison.png)

### Key Findings (Random Forest, permutation importance):
1. **HTTPS (`is_https`):** The strongest feature. In this dataset every legitimate URL uses HTTPS, so plain HTTP almost always means phishing. In real traffic this is much weaker: most phishing sites today also use HTTPS.
2. **URL Length (`url_length`) and digits (`qty_digits`):** Phishing URLs are longer and contain more digits (random IDs, tracking parameters).
3. **Subdomains (`qty_subdomains`):** Attackers use multi-level subdomains to imitate real brands (e.g. `https://login.paypal.com.secure-update.net/`).

## 🚩 Known false positives

Because of the dataset bias, the model flags legitimate URLs that have a path:

| URL | Prediction | Phishing score |
| :--- | :---: | :---: |
| `https://www.wikipedia.org` | LEGITIMATE | 2.0% |
| `https://en.wikipedia.org/wiki/Phishing` | LEGITIMATE | 15.2% |
| `https://accounts.google.com/signin/v2/identifier` | **PHISHING** ❌ | 93.3% |
| `https://github.com/limpyf/phishing-url-detector` | **PHISHING** ❌ | 99.9% |
| `https://paypal-security-login.com` | PHISHING ✅ | 100.0% |
| `http://192.168.1.1/login.php` | PHISHING ✅ | 100.0% |

Improving this needs legitimate URLs with paths in the training data (e.g. internal pages of popular sites) — planned as future work.

---

## 🧪 Tests

```bash
python -m pytest
```

Unit tests cover feature extraction (IP detection, HTTPS, subdomains, keywords, bad input) and data cleaning (duplicates, label inversion).

---

## ⚙️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/limpyf/phishing-url-detector.git
   cd phishing-url-detector
   ```

2. **Create and activate a virtual environment:**
   ```bash
   py -m venv venv
   # Windows:
   .\venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Add the dataset:**
   Download `PhiUSIIL_Phishing_URL_Dataset.csv` from [UCI](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) and place it inside `data/raw/`.

---

## 💻 CLI Usage Guide

The unified entry script `main.py` is the interface for pipeline operations:

### 1. Preprocess and Train All Models
Runs cleaning, extracts features, performs stratified split, fits the scaler, trains all 4 classifiers, selects the best one by cross-validation and evaluates on the test set:
```bash
python main.py --train
```

### 2. Re-Evaluate and Replot
Loads existing models and scaler, runs test set evaluation, updates comparison tables, and saves updated charts to `assets/plots/`:
```bash
python main.py --evaluate
```

### 3. Live URL Prediction
Classifies a URL string using the saved best model (`best_model.joblib`). The URL is **not** visited:
```bash
python main.py --predict "https://paypal-security-login.com"
```

**Output Example:**
```text
============================================================
PHISHING URL DETECTOR - ANALYSIS
============================================================
Target URL: https://paypal-security-login.com

Prediction: PHISHING

Phishing probability (model score): 100.0%

Detected indicators:
 ✓ contains_login
 ✓ multiple_hyphens (2 hyphens)
============================================================
```

> The probability is the raw model score, not a calibrated guarantee.

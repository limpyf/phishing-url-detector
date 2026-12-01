import os
import sys
import argparse

import joblib
import pandas as pd

if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from src.utils import MODELS_DIR
from src.feature_engineering import (
    extract_features_from_url, FEATURE_COLUMNS, NUMERICAL_COLUMNS, KEYWORDS,
)


def print_indicator(desc):
    try:
        print(f" ✓ {desc}")
    except UnicodeEncodeError:
        print(f" [+] {desc}")


def get_indicators(raw_features: dict) -> list:
    """Return human-readable suspicious patterns found in the raw (unscaled) features."""
    indicators = [f"contains_{kw}" for kw in KEYWORDS if raw_features[f"keyword_{kw}"] == 1]

    if raw_features['qty_hyphens'] > 1:
        indicators.append(f"multiple_hyphens ({raw_features['qty_hyphens']} hyphens)")
    if raw_features['url_length'] > 75:
        indicators.append(f"long_url ({raw_features['url_length']} chars)")
    if raw_features['is_https'] == 0:
        indicators.append("no_https")
    if raw_features['is_ip'] == 1:
        indicators.append("raw_ip_address")
    if raw_features['qty_dots'] > 3:
        indicators.append(f"multiple_dots ({raw_features['qty_dots']} dots)")
    if raw_features['qty_subdomains'] > 1:
        indicators.append(f"multiple_subdomains ({raw_features['qty_subdomains']} subdomains)")

    return indicators


def predict_url(url) -> bool:
    if not url or not url.strip():
        print("ERROR: URL cannot be empty.")
        return False

    raw_features = extract_features_from_url(url)
    df_feats = pd.DataFrame([raw_features], columns=FEATURE_COLUMNS)

    scaler_path = os.path.join(MODELS_DIR, "scaler.joblib")
    best_model_path = os.path.join(MODELS_DIR, "best_model.joblib")
    if not os.path.exists(scaler_path) or not os.path.exists(best_model_path):
        print("ERROR: Trained model or scaler not found. Run: python main.py --train")
        return False

    scaler = joblib.load(scaler_path)
    df_feats[NUMERICAL_COLUMNS] = scaler.transform(df_feats[NUMERICAL_COLUMNS])

    model = joblib.load(best_model_path)
    pred = model.predict(df_feats)[0]

    color_red = "\033[91m"
    color_green = "\033[92m"
    color_bold = "\033[1m"
    color_reset = "\033[0m"

    if pred == 1:
        pred_label = f"{color_red}{color_bold}PHISHING{color_reset}"
    else:
        pred_label = f"{color_green}{color_bold}LEGITIMATE{color_reset}"

    print(f"Prediction: {pred_label}\n")
    if hasattr(model, "predict_proba"):
        phishing_prob = model.predict_proba(df_feats)[0][1]
        print(f"Phishing probability (model score): {phishing_prob * 100:.1f}%\n")

    print("Detected indicators:")
    indicators = get_indicators(raw_features)
    for desc in indicators:
        print_indicator(desc)
    if not indicators:
        print("  None (No common suspicious patterns detected)")

    print("=" * 60)
    return True


def main():
    parser = argparse.ArgumentParser(description="Predict if a URL is Phishing or Legitimate.")
    parser.add_argument("--url", type=str, required=True, help="The URL to analyze")
    args = parser.parse_args()

    print("=" * 60)
    print("PHISHING URL DETECTOR - ANALYSIS")
    print("=" * 60)
    print(f"Target URL: {args.url}\n")
    if not predict_url(args.url):
        sys.exit(1)


if __name__ == "__main__":
    main()

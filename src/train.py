import os
import time

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from xgboost import XGBClassifier

from src.utils import PROCESSED_DATA_DIR, MODELS_DIR


def load_train_data():
    train_path = os.path.join(PROCESSED_DATA_DIR, "train_features.csv")
    if not os.path.exists(train_path):
        raise FileNotFoundError(f"Processed training data not found at {train_path}.")

    print(f"Loading training data from {train_path}...")
    df = pd.read_csv(train_path)
    X = df.drop(columns=['label'])
    y = df['label']
    print(f"Features shape: {X.shape}, Target distribution: Phishing: {sum(y == 1)}, Legitimate: {sum(y == 0)}")
    return X, y


def get_models() -> dict:
    """Return fresh (unfitted) instances of all candidate models."""
    return {
        "baseline": DummyClassifier(strategy="most_frequent"),
        "logistic_regression": LogisticRegression(max_iter=1000, random_state=42),
        "random_forest": RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1),
        "xgboost": XGBClassifier(n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42, n_jobs=-1),
    }


def train_and_save_models() -> str:
    """Train all models, choose the best one by cross-validation on TRAIN data only."""
    X_train, y_train = load_train_data()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    best_name, best_score = None, -1.0
    for name, model in get_models().items():
        print(f"\nModel: {name.upper()}")

        if name != "baseline":
            scores = cross_val_score(model, X_train, y_train, cv=cv, scoring="f1", n_jobs=-1)
            print(f"  5-fold CV f1: {scores.mean():.4f} (+/- {scores.std():.4f})")
            if scores.mean() > best_score:
                best_name, best_score = name, scores.mean()

        start_time = time.time()
        model.fit(X_train, y_train)
        print(f"  Trained on full train set in {time.time() - start_time:.2f} s")
        joblib.dump(model, os.path.join(MODELS_DIR, f"{name}.joblib"))

    best_model = joblib.load(os.path.join(MODELS_DIR, f"{best_name}.joblib"))
    joblib.dump(best_model, os.path.join(MODELS_DIR, "best_model.joblib"))
    with open(os.path.join(MODELS_DIR, "best_model_name.txt"), "w", encoding="utf-8") as f:
        f.write(best_name)

    print(f"\nBest model by CV f1: {best_name.upper()} ({best_score:.4f})")
    return best_name


if __name__ == "__main__":
    train_and_save_models()

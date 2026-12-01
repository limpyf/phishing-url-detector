import os
import time

import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from src.utils import LOCAL_RAW_PATH, PROCESSED_DATA_DIR, MODELS_DIR
from src.feature_engineering import batch_extract_features, NUMERICAL_COLUMNS


def load_raw_data() -> pd.DataFrame:
    if not os.path.exists(LOCAL_RAW_PATH):
        raise FileNotFoundError(
            f"Raw dataset not found at {LOCAL_RAW_PATH}. Please ensure the "
            "PhiUSIIL_Phishing_URL_Dataset.csv dataset file is placed inside the data/raw/ directory."
        )

    print(f"Loading raw dataset from {LOCAL_RAW_PATH}...")
    df = pd.read_csv(LOCAL_RAW_PATH, usecols=['URL', 'label'])
    print(f"Loaded {len(df):,} samples.")
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Drop missing values and duplicate URLs, invert labels (1 = phishing)."""
    initial_count = len(df)
    df = df.dropna(subset=['URL', 'label']).copy()
    df['URL'] = df['URL'].astype(str).str.strip()

    # The same URL in train and test would leak information and inflate metrics.
    df = df.drop_duplicates(subset=['URL', 'label'])
    # A URL that is still repeated has two different labels - it is ambiguous, drop it.
    df = df[~df['URL'].duplicated(keep=False)]

    removed = initial_count - len(df)
    if removed:
        print(f"Removed {removed:,} rows (missing values / duplicate URLs).")

    # Original dataset: 1 = legitimate, 0 = phishing. We use 1 = phishing.
    df['label'] = 1 - df['label'].astype(int)
    return df.reset_index(drop=True)


def preprocess_and_save():
    df = clean_data(load_raw_data())

    print("Extracting handcrafted features from URLs...")
    start_time = time.time()
    X = batch_extract_features(df['URL'])
    y = df['label']
    print(f"Feature extraction completed in {time.time() - start_time:.2f} seconds.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    print("Scaling numerical features...")
    scaler = StandardScaler()

    X_train_scaled = X_train.copy()
    X_test_scaled = X_test.copy()

    X_train_scaled[NUMERICAL_COLUMNS] = scaler.fit_transform(X_train[NUMERICAL_COLUMNS])
    X_test_scaled[NUMERICAL_COLUMNS] = scaler.transform(X_test[NUMERICAL_COLUMNS])

    scaler_path = os.path.join(MODELS_DIR, "scaler.joblib")
    joblib.dump(scaler, scaler_path)
    print(f"Scaler saved to {scaler_path}")

    train_data = X_train_scaled.copy()
    train_data['label'] = y_train

    test_data = X_test_scaled.copy()
    test_data['label'] = y_test

    train_path = os.path.join(PROCESSED_DATA_DIR, "train_features.csv")
    test_path = os.path.join(PROCESSED_DATA_DIR, "test_features.csv")

    print(f"Saving processed train data to {train_path}...")
    train_data.to_csv(train_path, index=False)

    print(f"Saving processed test data to {test_path}...")
    test_data.to_csv(test_path, index=False)

    print("Data preprocessing completed successfully.")


if __name__ == "__main__":
    preprocess_and_save()

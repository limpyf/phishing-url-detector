import pandas as pd
import pytest

from src.feature_engineering import (
    FEATURE_COLUMNS, KEYWORDS, NUMERICAL_COLUMNS,
    batch_extract_features, extract_features_from_url, is_valid_ip,
)
from src.preprocessing import clean_data


# --- IP detection -------------------------------------------------------------

@pytest.mark.parametrize("host", ["192.168.1.1", "10.0.0.5", "::1", "[2001:db8::1]", "2001:db8::1"])
def test_valid_ips(host):
    assert is_valid_ip(host)


@pytest.mark.parametrize("host", ["999.1.1.1", "abc:def", "google.com", "1.2.3", ""])
def test_invalid_ips(host):
    assert not is_valid_ip(host)


def test_ip_with_userinfo_and_port():
    feats = extract_features_from_url("http://google.com@10.0.0.5:8080/login")
    assert feats["is_ip"] == 1
    assert feats["qty_subdomains"] == 0


def test_ipv6_url():
    assert extract_features_from_url("http://[2001:db8::1]/")["is_ip"] == 1


# --- HTTPS ----------------------------------------------------------------------

def test_https():
    assert extract_features_from_url("https://example.com")["is_https"] == 1
    assert extract_features_from_url("HTTPS://example.com")["is_https"] == 1


@pytest.mark.parametrize("url", ["http://example.com", "httpsecure.com", "example.com"])
def test_not_https(url):
    assert extract_features_from_url(url)["is_https"] == 0


# --- Subdomains -----------------------------------------------------------------

@pytest.mark.parametrize("url, expected", [
    ("https://google.com", 0),
    ("https://www.google.com", 1),
    ("secure.paypal.verify.account.com", 3),
    ("http://192.168.1.1/login.php", 0),
    ("localhost", 0),
])
def test_subdomains(url, expected):
    assert extract_features_from_url(url)["qty_subdomains"] == expected


# --- Keywords and counts ----------------------------------------------------------

def test_keywords():
    feats = extract_features_from_url("https://paypal-LOGIN.com/Verify-Account")
    assert feats["keyword_login"] == 1
    assert feats["keyword_verify"] == 1
    assert feats["keyword_account"] == 1
    assert feats["keyword_banking"] == 0


def test_counts_and_strip():
    feats = extract_features_from_url("  http://a-b.com/?x=1&y=2  ")
    assert feats["url_length"] == len("http://a-b.com/?x=1&y=2")
    assert feats["qty_hyphens"] == 1
    assert feats["qty_digits"] == 2
    assert feats["qty_special_chars"] == 4  # ? = & =


# --- Bad input --------------------------------------------------------------------

@pytest.mark.parametrize("url", [None, 123, float("nan"), "", "   ", "http://[abc", "::::"])
def test_bad_input_does_not_crash(url):
    feats = extract_features_from_url(url)
    assert list(feats) == FEATURE_COLUMNS


# --- Column contract --------------------------------------------------------------

def test_feature_columns_contract():
    assert len(FEATURE_COLUMNS) == 8 + len(KEYWORDS)
    assert set(NUMERICAL_COLUMNS) <= set(FEATURE_COLUMNS)
    assert list(extract_features_from_url("https://example.com")) == FEATURE_COLUMNS
    df = batch_extract_features(["https://a.com", "http://b.org"])
    assert list(df.columns) == FEATURE_COLUMNS
    assert len(df) == 2


# --- clean_data -------------------------------------------------------------------

def test_clean_data_dedup_and_label_inversion():
    raw = pd.DataFrame({
        "URL": [
            "https://a.com", "https://a.com ",   # duplicate after strip, same label
            "https://b.com", "https://b.com",    # conflicting labels -> dropped
            "https://c.com",
            None,                                # missing URL
            "https://d.com",
        ],
        "label": [1, 1, 1, 0, 0, 1, None],
    })
    df = clean_data(raw)

    assert sorted(df["URL"]) == ["https://a.com", "https://c.com"]
    assert not df["URL"].duplicated().any()
    # 1 = legitimate in the source data -> 0 after inversion; 0 = phishing -> 1.
    labels = dict(zip(df["URL"], df["label"]))
    assert labels == {"https://a.com": 0, "https://c.com": 1}
    assert list(df.index) == list(range(len(df)))

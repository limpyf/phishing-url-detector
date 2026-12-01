import ipaddress
from urllib.parse import urlparse

import pandas as pd

KEYWORDS = ['login', 'verify', 'secure', 'update', 'account', 'password', 'banking', 'confirm']

NUMERICAL_COLUMNS = [
    'url_length', 'qty_digits', 'qty_dots', 'qty_hyphens',
    'qty_subdomains', 'qty_special_chars',
]

FEATURE_COLUMNS = [
    'url_length', 'qty_digits', 'qty_dots', 'qty_hyphens', 'is_https', 'is_ip',
    'qty_subdomains', 'qty_special_chars',
] + [f"keyword_{kw}" for kw in KEYWORDS]

SPECIAL_CHARS = ['@', '?', '=', '&', '%']


def is_valid_ip(host: str) -> bool:
    """Return True if host is a valid IPv4 or IPv6 address."""
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def extract_features_from_url(url) -> dict:
    """Extract handcrafted lexical features from a single URL."""
    if not isinstance(url, str):
        url = ""
    url = url.strip()
    url_lower = url.lower()

    try:
        parsed_url = urlparse(url)
        if not parsed_url.scheme:
            parsed_url = urlparse("http://" + url)
        host = parsed_url.hostname or ""
    except ValueError:
        # Malformed URLs such as "http://[abc" raise in urlparse.
        host = ""

    is_ip = is_valid_ip(host)
    host_parts = [p for p in host.split('.') if p]
    qty_subdomains = 0 if is_ip else max(len(host_parts) - 2, 0)

    features = {
        'url_length': len(url),
        'qty_digits': sum(c.isdigit() for c in url),
        'qty_dots': url.count('.'),
        'qty_hyphens': url.count('-'),
        'is_https': 1 if url_lower.startswith("https://") else 0,
        'is_ip': 1 if is_ip else 0,
        'qty_subdomains': qty_subdomains,
        'qty_special_chars': sum(url.count(char) for char in SPECIAL_CHARS),
    }
    for kw in KEYWORDS:
        features[f"keyword_{kw}"] = 1 if kw in url_lower else 0

    return features


def batch_extract_features(urls) -> pd.DataFrame:
    """Extract features for an iterable of URLs; columns follow FEATURE_COLUMNS."""
    return pd.DataFrame([extract_features_from_url(url) for url in urls], columns=FEATURE_COLUMNS)


if __name__ == "__main__":
    test_urls = [
        "https://www.google.com",
        "http://192.168.1.1/login.php",
        "https://paypal-security-login-update.com/verify-account?user=test",
        "secure.paypal.verify.account.com",
    ]

    print("Extracting features for test URLs:")
    for url in test_urls:
        print(f"\nURL: {url}")
        for k, v in extract_features_from_url(url).items():
            print(f"  {k}: {v}")

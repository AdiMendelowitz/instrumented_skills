import pandas as pd


def featurise(urls: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({
        "length": urls.str.len(),
        "dots": urls.str.count(r"\."),
        "digits": urls.str.count(r"\d"),
        "has_at": urls.str.contains("@").astype(int),
        "https": urls.str.startswith("https").astype(int),
    })

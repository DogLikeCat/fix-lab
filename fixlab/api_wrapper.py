import requests
import pandas as pd
import os


# Read API key from environment variable
def _require_api_key():
    api_key = os.getenv("API_KEY")
    if not api_key:
        raise ValueError("❌ API_KEY not found. Run: export API_KEY='your_key_here'")
    return api_key


def get_tickers():
    api_key = _require_api_key()
    url = f"https://finnhub.io/api/v1/stock/symbol?exchange=US&token={api_key}"
    response = requests.get(url)
    data = response.json()
    df = pd.DataFrame(data)
    # Only common stocks in USD
    df = df[(df["type"] == "Common Stock") & (df["currency"] == "USD")]
    return df


def get_quote(ticker):
    api_key = _require_api_key()
    url = f"https://finnhub.io/api/v1/quote?symbol={ticker}&token={api_key}"
    response = requests.get(url)
    data = response.json()
    return data


def get_profile(ticker):
    api_key = _require_api_key()
    url = f"https://finnhub.io/api/v1/stock/profile2?symbol={ticker}&token={api_key}"
    response = requests.get(url)
    profile = response.json()
    return profile


if __name__ == "__main__":
    breakpoint()

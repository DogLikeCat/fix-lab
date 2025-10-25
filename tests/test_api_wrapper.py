import pandas as pd
from fixlab import api_wrapper


class DummyResponse:
    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data


def test_get_tickers_filters_common_us(monkeypatch):
    sample = [
        {"symbol": "AAPL", "type": "Common Stock", "currency": "USD"},
        {"symbol": "TSLA", "type": "ADR", "currency": "USD"},
        {"symbol": "XYZ", "type": "Common Stock", "currency": "EUR"},
    ]

    monkeypatch.setenv("API_KEY", "DUMMY")
    monkeypatch.setattr(
        api_wrapper.requests,
        "get",
        lambda url: DummyResponse(sample),
    )

    df = api_wrapper.get_tickers()
    # Should only include the AAPL row
    assert isinstance(df, pd.DataFrame)
    assert "AAPL" in df["symbol"].values
    assert "TSLA" not in df["symbol"].values


def test_get_profile(monkeypatch):
    profile = {"name": "Test Co", "ticker": "TST"}

    monkeypatch.setenv("API_KEY", "DUMMY")
    monkeypatch.setattr(api_wrapper.requests, "get", lambda url: DummyResponse(profile))

    p = api_wrapper.get_profile("TST")
    assert p["name"] == "Test Co"


def test_get_quote(monkeypatch):
    quote = {"c": 100.0, "h": 101.0}

    monkeypatch.setenv("API_KEY", "DUMMY")
    monkeypatch.setattr(api_wrapper.requests, "get", lambda url: DummyResponse(quote))

    q = api_wrapper.get_quote("TST")
    assert q["c"] == 100.0

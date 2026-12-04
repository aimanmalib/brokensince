import io
import pandas as pd


def test_tz_index_roundtrip():
    idx = pd.date_range("2024-01-01", periods=5, freq="D", tz="Europe/Berlin")
    df = pd.DataFrame({"value": range(5, 10)}, index=idx)
    buf = io.BytesIO()
    df.to_parquet(buf)
    buf.seek(0)
    res = pd.read_parquet(buf)
    assert str(res.index.tz) == "Europe/Berlin"

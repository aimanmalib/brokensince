from io import StringIO
import pandas as pd

def test_mixed_fraction():
    data = "timestamp,v\n2026-01-18T09:54:55,1\n2026-01-18T09:55:06.003724,2\n"
    df = pd.read_csv(StringIO(data), parse_dates=["timestamp"])
    assert pd.api.types.is_datetime64_any_dtype(df["timestamp"])

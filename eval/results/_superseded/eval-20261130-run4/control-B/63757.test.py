import pandas as pd, io
def test_x():
    s = "timestamp,v\n2026-01-18T09:54:55.992045,1\n2026-01-18T09:55:06.003724,2\n2026-01-18T09:55:16,3\n"
    d = pd.read_csv(io.StringIO(s), parse_dates=["timestamp"])
    assert pd.api.types.is_datetime64_any_dtype(d["timestamp"])
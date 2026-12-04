import io
import pandas as pd

def test_mixed_fraction():
    csv = "timestamp,v\n2026-01-18T09:54:55.992045,1\n2026-01-19T16:08:22.997793,2\n2026-01-19T16:09:55,3\n2026-01-19T16:12:13.636429,4\n"
    df = pd.read_csv(io.StringIO(csv), parse_dates=["timestamp"])
    assert pd.api.types.is_datetime64_any_dtype(df["timestamp"])

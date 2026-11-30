import io
import pandas as pd

CSV = """timestamp,v
2026-01-18T09:54:55.992045,1
2026-01-19T16:08:22.997793,2
2026-01-19T16:09:55,3
2026-01-19T16:12:13.636429,4
"""

def test_parse():
    df = pd.read_csv(io.StringIO(CSV), parse_dates=["timestamp"])
    assert pd.api.types.is_datetime64_any_dtype(df["timestamp"])

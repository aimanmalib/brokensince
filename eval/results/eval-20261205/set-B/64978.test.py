import io
import pandas as pd
import pandas._testing as tm


def test_read_parquet_tzaware_index():
    idx = pd.date_range(start="2024-01-01", periods=5, freq="D", tz="Europe/Berlin")
    df = pd.DataFrame({"value": range(5, 10)}, index=idx)
    buf = io.BytesIO()
    df.to_parquet(buf)
    buf.seek(0)
    result = pd.read_parquet(buf)
    tm.assert_frame_equal(result, df, check_freq=False)

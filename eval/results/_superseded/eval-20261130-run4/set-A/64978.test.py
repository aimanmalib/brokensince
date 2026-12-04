import pandas as pd
import pandas._testing as tm


def test_roundtrip_tz_index(tmp_path):
    idx = pd.date_range("2024-01-01", periods=5, freq="D", tz="Europe/Berlin")
    df = pd.DataFrame({"value": range(5, 10)}, index=idx)
    path = tmp_path / "a.parquet"
    df.to_parquet(path)
    result = pd.read_parquet(path)
    tm.assert_frame_equal(result, df)

import io
import pandas as pd
import pandas._testing as tm


def test_pyarrow_csv_timestamp_roundtrip():
    csv_data = "time\n2026-04-20 10:00:00\n2026-04-20 10:05:00\n2026-04-20 10:10:00\n"
    df = pd.read_csv(io.StringIO(csv_data), engine="pyarrow")
    df["time"] = pd.to_datetime(df["time"])
    df["time"] = df["time"].astype("int64")
    df["time"] = pd.to_datetime(df["time"], unit="ns")
    expected = pd.to_datetime(
        pd.Series(["2026-04-20 10:00:00", "2026-04-20 10:05:00", "2026-04-20 10:10:00"])
    ).astype("datetime64[ns]")
    tm.assert_series_equal(df["time"].astype("datetime64[ns]"), expected, check_names=False)

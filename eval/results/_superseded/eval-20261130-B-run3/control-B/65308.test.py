import io
import pandas as pd

def test_pyarrow_csv_timestamp_roundtrip():
    csv_data = "time\n2026-04-20 10:00:00\n2026-04-20 10:05:00\n2026-04-20 10:10:00\n"
    df = pd.read_csv(io.StringIO(csv_data), engine="pyarrow")
    df['time'] = pd.to_datetime(df['time'])
    df['time'] = df['time'].astype('int64')
    df['time'] = pd.to_datetime(df['time'], unit='ns')
    assert df['time'].iloc[0] == pd.Timestamp("2026-04-20 10:00:00")

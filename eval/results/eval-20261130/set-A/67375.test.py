import io
import pandas as pd


def test_usecols_lowmem_mixed():
    n_cols = 87
    pos = 50
    cols = [f"col_{i}" for i in range(n_cols)]
    cols[pos] = "Overall_Judgment"
    lines = [",".join(cols)]
    for i in range(20000):
        row = ["x"] * n_cols
        row[pos] = "YES" if i < 8192 else ""
        lines.append(",".join(row))
    data = "\n".join(lines) + "\n"
    df = pd.read_csv(io.StringIO(data), usecols=["Overall_Judgment"])
    assert len(df) == 20000

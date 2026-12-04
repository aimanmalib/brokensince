import io
import pandas as pd

def test_usecols_mixed_lowmem():
    n_cols, n_rows, pos, switch = 87, 20000, 50, 8192
    cols = [f"col_{i}" for i in range(n_cols)]
    cols[pos] = "Overall_Judgment"
    lines = [",".join(cols)]
    for i in range(n_rows):
        row = ["x"] * n_cols
        row[pos] = "YES" if i < switch else ""
        lines.append(",".join(row))
    data = "\n".join(lines) + "\n"
    df = pd.read_csv(io.StringIO(data), usecols=["Overall_Judgment"])
    assert len(df) == n_rows

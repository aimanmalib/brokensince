import io
import warnings
import pandas as pd


def test_usecols_low_memory_mixed_dtype():
    n_cols = 87
    pos = 50
    header = [f"col_{i}" for i in range(n_cols)]
    header[pos] = "target"
    lines = [",".join(header)]
    for i in range(20000):
        row = ["x"] * n_cols
        row[pos] = "YES" if i < 8192 else ""
        lines.append(",".join(row))
    data = "\n".join(lines) + "\n"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = pd.read_csv(io.StringIO(data), usecols=["target"])
    assert list(result.columns) == ["target"]
    assert len(result) == 20000

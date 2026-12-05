import pandas as pd
import pyarrow as pa

def test_x(tmp_path):
    df = pd.DataFrame({"c": ["a", "b"]}, dtype="string[pyarrow]")
    schema = pa.schema([pa.field("c", pa.string())])
    df.to_parquet(tmp_path / "a.parquet", schema=schema)

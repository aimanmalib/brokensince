import pandas as pd
import pyarrow as pa

def test_schema(tmp_path):
    txt = "a" * 1_000_000
    df = pd.DataFrame({"c": [txt] * 3000}, dtype="string[pyarrow]")
    schema = pa.schema([pa.field("c", pa.string())])
    df.to_parquet(tmp_path / "x.parquet", schema=schema)

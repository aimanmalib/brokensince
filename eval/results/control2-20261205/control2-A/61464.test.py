import pandas as pd
import pyarrow as pa
from decimal import Decimal

def test_decimal(tmp_path):
    p = str(tmp_path / "decimal.pq")
    df = pd.DataFrame({"a": [Decimal("123.00")]}, dtype="string[pyarrow]")
    df.to_parquet(p, schema=pa.schema([("a", pa.decimal128(5))]))
    result = pd.read_parquet(p)
    expected = pd.DataFrame({"a": ["123"]}, dtype="string[python]")
    pd.testing.assert_frame_equal(result, expected)

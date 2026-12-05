import pandas as pd
import pyarrow as pa
from decimal import Decimal


def test_roundtrip_decimal(tmp_path):
    path = str(tmp_path / "decimal.pq")
    df = pd.DataFrame({"a": [Decimal("123.00")]}, dtype="string[pyarrow]")
    df.to_parquet(path, schema=pa.schema([("a", pa.decimal128(5))]))
    result = pd.read_parquet(path)
    expected = pd.DataFrame({"a": ["123"]}, dtype="string[python]")
    pd.testing.assert_frame_equal(result, expected)

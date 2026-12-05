import pandas as pd
import pyarrow as pa


def test_roundtrip_list_arrow_dtype():
    df = pd.DataFrame(
        {"list_col": pd.Series([[1, 2]], dtype=pd.ArrowDtype(pa.list_(pa.uint32())))}
    )
    table = pa.Table.from_pandas(df)
    table.to_pandas()

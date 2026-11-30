import pandas as pd
from io import BytesIO

DATA = b'a\n"x\x00y"\n"x\x00z"\n"x"\n'


def test_object_dtype_distinct_nul_fields():
    result = pd.read_csv(BytesIO(DATA), dtype=object, keep_default_na=False)["a"].tolist()
    assert result == ["x\x00y", "x\x00z", "x"]


def test_category_dtype_distinct_nul_fields():
    result = pd.read_csv(BytesIO(DATA), dtype="category", keep_default_na=False)["a"].tolist()
    assert result == ["x\x00y", "x\x00z", "x"]

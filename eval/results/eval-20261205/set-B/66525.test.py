from io import BytesIO
import pandas as pd

DATA = b'a\n"x\x00y"\n"x\x00z"\n"x"\n'
EXPECTED = ["x\x00y", "x\x00z", "x"]


def test_object_dtype():
    res = pd.read_csv(BytesIO(DATA), dtype=object, keep_default_na=False)
    assert res["a"].tolist() == EXPECTED


def test_category_dtype():
    res = pd.read_csv(BytesIO(DATA), dtype="category", keep_default_na=False)
    assert res["a"].tolist() == EXPECTED

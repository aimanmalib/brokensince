import pandas as pd
from io import BytesIO


def test_int_nul():
    s = pd.read_csv(BytesIO(b'a\n1\n"1\x00xyz"\n3\n'))["a"]
    assert s.tolist() == ["1", "1\x00xyz", "3"]


def test_bool_nul():
    s = pd.read_csv(BytesIO(b'a\nTrue\n"True\x00xyz"\nFalse\n'))["a"]
    assert s.tolist() == ["True", "True\x00xyz", "False"]

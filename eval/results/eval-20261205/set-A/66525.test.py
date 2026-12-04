import pandas as pd
from io import BytesIO

def test_nul_object():
    data = b'a\n"x\x00y"\n"x\x00z"\n"x"\n'
    res = pd.read_csv(BytesIO(data), dtype=object, keep_default_na=False)["a"].tolist()
    assert res == ['x\x00y', 'x\x00z', 'x']

import io
import pandas as pd

def test_none_string_default_na():
    # documented: "None" is in the default na_values list (since pandas 2.0)
    df = pd.read_csv(io.StringIO("Header\nAlone\nNone\n"))
    assert df["Header"].isna().tolist() == [False, True]
    df = pd.read_csv(io.StringIO("Header\nAlone\nNone\n"), keep_default_na=False)
    assert df["Header"].tolist() == ["Alone", "None"]

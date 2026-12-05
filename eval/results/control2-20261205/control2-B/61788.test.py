import io
import pandas as pd

def test_none_string_default_na():
    buf = io.BytesIO()
    pd.DataFrame({"Header": ["Alone", "None"]}).to_excel(buf, index=False)
    buf.seek(0)
    # documented: "None" is in the default na_values; opt out explicitly
    result = pd.read_excel(buf, keep_default_na=False, na_values=[""])
    assert result["Header"].tolist() == ["Alone", "None"]

import io
import pytest
import pandas as pd


@pytest.mark.parametrize("parser", ["lxml", "etree"])
def test_to_xml_text_buffer(parser):
    if parser == "lxml":
        pytest.importorskip("lxml")
    df = pd.DataFrame({"a": [1]})
    buf = io.StringIO()
    df.to_xml(buf, parser=parser)
    assert "<a>1</a>" in buf.getvalue()

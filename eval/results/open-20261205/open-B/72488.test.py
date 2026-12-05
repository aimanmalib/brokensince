import pytest
from pandas.io.excel._xlsxwriter import XlsxWriter


def test_check_extension_message_has_engine_name():
    with pytest.raises(ValueError, match="Invalid extension") as excinfo:
        XlsxWriter.check_extension(".xlsm")
    msg = str(excinfo.value)
    if "'xlsxwriter'" not in msg:
        raise ValueError(f"engine name missing from message: {msg}")

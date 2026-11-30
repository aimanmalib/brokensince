import pandas as pd
import pandas._testing as tm


def test_legacy_state_copy_keeps_name():
    ser0 = pd.Series(["a"], name="hi")
    state = ser0.__getstate__()
    # legacy (<2.1) pickles stored the name under "name" rather than "_name"
    state = dict(state)
    state["_metadata"] = ["name"]
    state["name"] = state.pop("_name", "hi")
    ser = pd.Series.__new__(pd.Series)
    ser.__setstate__(state)
    tm.assert_series_equal(ser, ser0)
    tm.assert_series_equal(ser, ser.copy())

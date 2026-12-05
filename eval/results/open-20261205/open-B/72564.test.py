import pandas as pd
import pandas._testing as tm


def test_timedelta_days_no_warning():
    with tm.assert_produces_warning(None):
        result = pd.Timedelta(days=7)
    assert result == pd.Timedelta("7 days")

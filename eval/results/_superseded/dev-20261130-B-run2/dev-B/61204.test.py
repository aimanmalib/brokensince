import datetime
import numpy as np
import pandas as pd
import pandas._testing as tm


def test_min_date_with_nan():
    df = pd.DataFrame(
        {"dates": [np.nan, np.nan, datetime.date(2025, 1, 3), datetime.date(2025, 1, 4)]}
    )
    result = df.min(axis=0)
    expected = pd.Series([datetime.date(2025, 1, 3)], index=["dates"], dtype=object)
    tm.assert_series_equal(result, expected)

import pandas as pd
import pandas._testing as tm


def test_groupby_median_datetime_excludes_nat():
    df = pd.DataFrame(
        {
            "group": [1, 1, 1, 1],
            "time": pd.to_datetime(
                ["2025-11-18 10:00:00", "2025-11-18 11:00:00", "NaT", "NaT"]
            ),
        }
    )
    result = df.groupby("group").median()
    expected = pd.DataFrame(
        {"time": pd.to_datetime(["2025-11-18 10:30:00"])},
        index=pd.Index([1], name="group"),
    )
    tm.assert_frame_equal(result, expected)

import pandas as pd


def test_concat_interval_overlapping_levels():
    value_index = pd.IntervalIndex.from_tuples([(0.0, 1.0), (1.0, 2.0)], name="foo")
    level_index = pd.IntervalIndex.from_tuples([(0.0, 10.0), (0.0, 20.0)], name="bar")

    values = [
        pd.Series([1.0, 3.0], name=pd.Interval(0.0, 10.0), index=value_index),
        pd.Series([5.0, 7.0], name=pd.Interval(0.0, 20.0), index=value_index),
    ]

    result = pd.concat(values, keys=level_index, levels=[level_index], names=["bar"])

    expected = pd.Series(
        [1.0, 3.0, 5.0, 7.0],
        index=pd.MultiIndex.from_product([level_index, value_index]),
    )

    pd.testing.assert_series_equal(result, expected)

import pandas as pd
import pandas._testing as tm


def test_unstack_sort_false_after_groupby_sort_false():
    mi = pd.MultiIndex.from_tuples(
        [("A", "1"), ("A", "2"), ("B", "1"), ("B", "2"), ("C", "1"),
         ("C", "2"), ("A", "3"), ("B", "3"), ("C", "3")],
        names=["level_1", "level_2"],
    )
    values = [f"{a} {b}" for a, b in mi]
    s = pd.Series(values, index=mi, name="Example")
    result = s.groupby(["level_1", "level_2"], sort=False).sum().unstack("level_2", sort=False)
    expected = pd.DataFrame(
        [["A 1", "A 2", "A 3"], ["B 1", "B 2", "B 3"], ["C 1", "C 2", "C 3"]],
        index=pd.Index(["A", "B", "C"], name="level_1"),
        columns=pd.Index(["1", "2", "3"], name="level_2"),
    )
    expected.columns.name = "level_2"
    tm.assert_frame_equal(result, expected)

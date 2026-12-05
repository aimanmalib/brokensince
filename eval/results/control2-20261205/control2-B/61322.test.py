import random
import string

import pandas as pd


def test_sorted_merge_memory():
    random.seed(42)
    txt = "".join(random.choices(string.printable, k=int(1e4)))
    n = 20000
    num = random.choices(range(int(1e6)), k=n)
    a = pd.Series(num, dtype="Int64")
    b = pd.Series([txt] * n, dtype="string[pyarrow]")
    lhs = pd.DataFrame({"a": a, "b": b})
    lhs = pd.concat([lhs, lhs], ignore_index=True)
    rhs = pd.DataFrame({"a": a}).drop_duplicates()
    nosort = pd.merge(left=lhs, right=rhs, on="a", sort=False)
    srt = pd.merge(left=lhs, right=rhs, on="a", sort=True)
    assert srt["b"].memory_usage(deep=True) <= nosort["b"].memory_usage(deep=True) * 1.1

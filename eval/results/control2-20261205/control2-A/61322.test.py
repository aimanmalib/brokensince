import pandas as pd

def test_merge_sort_memory():
    txt = "x" * 1000
    n = 5000
    a = pd.Series(range(n), dtype="Int64")
    b = pd.Series([txt] * n, dtype="string[pyarrow]")
    lhs = pd.DataFrame({"a": a, "b": b})
    lhs = pd.concat([lhs, lhs], ignore_index=True)
    rhs = pd.DataFrame({"a": a}).drop_duplicates()
    ns = pd.merge(lhs, rhs, on="a", sort=False)
    s = pd.merge(lhs, rhs, on="a", sort=True)
    assert s["b"].memory_usage(deep=True) == ns["b"].memory_usage(deep=True)

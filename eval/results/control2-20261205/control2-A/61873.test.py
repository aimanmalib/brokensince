import inspect
import pandas as pd


def test_float_precision_hint_has_round_trip():
    ann = inspect.signature(pd.read_csv).parameters["float_precision"].annotation
    assert "round_trip" in str(ann)

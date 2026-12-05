import inspect
import pandas.io.parsers.readers as readers


def test_float_precision_hint_includes_round_trip():
    ann = inspect.signature(readers.read_csv).parameters["float_precision"].annotation
    assert "round_trip" in str(ann)

import io
import pandas as pd


class Writer:
    def __init__(self):
        self._b = io.BytesIO()

    def write(self, data):
        return self._b.write(data)

    def flush(self):
        pass


def test_to_feather_file_like_without_closed():
    df = pd.DataFrame({"a": [1, 2, 3]})
    w = Writer()
    df.to_feather(w)
    assert len(w._b.getvalue()) > 0

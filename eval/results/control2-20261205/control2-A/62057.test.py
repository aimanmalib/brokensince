import pandas as pd

class W:
    def __init__(self):
        self.buf = bytearray()
    def write(self, b):
        self.buf += bytes(b)
        return len(b)
    def flush(self):
        pass

def test_to_feather_minimal_writer():
    df = pd.DataFrame({"a": [1, 2]})
    w = W()
    df.to_feather(w)
    assert len(w.buf) > 0

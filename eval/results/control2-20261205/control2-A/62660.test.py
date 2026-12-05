import io
import pandas as pd

DATA = """1;a;b;c;d;e;f;g;h;i
2;a;b;c;d;e;f;g;h;i
3;a;b;c;d;e;f;g;h;i;x
4;a;b;c;d;e;f;g;h;i
5;a;b;c;d;e;f;g;h;i;x;y
6;a;b;c;d;e;f;g;h;i
"""

def test_skip_bad_lines_index_col_false():
    names = [f"head{x:02}" for x in range(1, 11)]
    with pd.read_csv(io.StringIO(DATA), sep=";", names=names, index_col=False,
                     on_bad_lines="skip", chunksize=2, engine="python") as reader:
        df = pd.concat(list(reader))
    assert list(df["head01"]) == [1, 2, 4, 6]

from io import StringIO
import numpy as np
import pandas as pd
import pandas._testing as tm


def test_python_engine_keeps_single_blank_row():
    csv = "a,b\n\n1,2\n"
    expected = pd.DataFrame({"a": [np.nan, 1.0], "b": [np.nan, 2.0]})
    result = pd.read_csv(StringIO(csv), engine="python", skip_blank_lines=False)
    tm.assert_frame_equal(result, expected)

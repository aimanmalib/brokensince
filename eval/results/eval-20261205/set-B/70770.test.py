import pandas as pd
import pandas._testing as tm


def test_str_replace_unicode_w():
    ser = pd.Series(["café crème!", "Müller-Lüdenscheidt", "東京 2024"])
    result = ser.str.replace(r"[^\w\s]", "", regex=True)
    expected = pd.Series(["café crème", "MüllerLüdenscheidt", "東京 2024"])
    tm.assert_series_equal(result, expected)


def test_str_fullmatch_unicode_w():
    assert pd.Series(["naïve"]).str.fullmatch(r"\w+")[0]

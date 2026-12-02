import pandas as pd


def test_unicode_word_regex():
    ser = pd.Series(["café crème!", "Müller-Lüdenscheidt", "東京 2024"])
    result = ser.str.replace(r"[^\w\s]", "", regex=True).tolist()
    assert result == ["café crème", "MüllerLüdenscheidt", "東京 2024"]


def test_fullmatch_unicode():
    assert pd.Series(["naïve"]).str.fullmatch(r"\w+")[0]

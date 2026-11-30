import pandas as pd

def test_replace_unicode_w():
    ser = pd.Series(["café crème!", "Müller-Lüdenscheidt", "東京 2024"])
    assert ser.str.replace(r"[^\w\s]", "", regex=True).tolist() == ['café crème', 'MüllerLüdenscheidt', '東京 2024']

def test_fullmatch():
    assert pd.Series(["naïve"]).str.fullmatch(r"\w+")[0]

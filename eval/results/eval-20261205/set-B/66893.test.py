import pandas as pd


def test_get_group_sort_false_categorical_multi_key():
    cats = ["low", "mid"]
    rows = [(x, g, f"{g}@{x}") for x in [0, 1, 2] for g in ["mid", "low"]]
    df = pd.DataFrame(rows, columns=["x", "g", "tag"])
    df["g"] = pd.Categorical(df["g"], categories=cats, ordered=True)
    gb = df.groupby(["x", "g"], sort=False, observed=False)
    for x in [0, 1, 2]:
        for cat in cats:
            assert gb.get_group((x, cat))["tag"].item() == f"{cat}@{x}"
    for k, v in gb.indices.items():
        assert df.loc[v, "tag"].item() == f"{k[1]}@{k[0]}"

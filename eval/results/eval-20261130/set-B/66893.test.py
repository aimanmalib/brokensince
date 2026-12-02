import pandas as pd


def test_indices_match_get_group():
    cats = ["low", "mid"]
    rows = [(x, g, f"{g}@{x}") for x in [0, 1, 2] for g in ["mid", "low"]]
    df = pd.DataFrame(rows, columns=["x", "g", "tag"])
    df["g"] = pd.Categorical(df["g"], categories=cats, ordered=True)
    gb = df.groupby(["x", "g"], sort=False, observed=False)
    for cat in cats:
        assert gb.get_group((0, cat))["tag"].item() == f"{cat}@0"
    for k, v in gb.indices.items():
        assert df.loc[v, "tag"].item() == f"{k[1]}@{k[0]}"

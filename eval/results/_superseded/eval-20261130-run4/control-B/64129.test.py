import pandas as pd

def test_unique_item():
    df = pd.DataFrame([
        {"person": "John", "userName": "Johnny1234"},
        {"person": "Jane", "userName": "Jane3"},
    ])
    person = df.query("userName == 'Johnny1234'")["person"].unique().item()
    assert person == "John"

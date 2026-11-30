import pandas as pd
from pandas._libs.tslibs import timezones


def test_zoneinfo_transitions_sorted():
    pd.Timestamp("2000-01-01", tz="US/Eastern")
    trans = timezones.dst_cache["zoneinfo/US/Eastern"][0]
    assert (trans[1:] >= trans[:-1]).all()

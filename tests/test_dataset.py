from brokensince import dataset

RELS = ["2.3.3", "3.0.0", "3.0.1", "3.0.2", "3.0.3", "3.0.5", "3.1.0"]


def test_exclusions():
    assert dataset.exclusion("import pandas as pd\ndf.plot()", []) == "gui_plot"
    assert dataset.exclusion("pd.read_csv('data.csv')", []) == "needs_file"
    assert dataset.exclusion("df.to_csv('x.csv')\npd.read_csv('x.csv')", []) is None
    assert dataset.exclusion("import scipy\nimport pandas", []) == "needs_package:scipy"
    assert dataset.exclusion("import numpy as np\nimport datetime", []) is None
    assert dataset.exclusion("pd.read_csv('https://x/y.csv')", []) == "network"
    assert dataset.exclusion("import pandas", ["Bug", "Windows"]) == "platform_specific"


def test_first_release_skips_yanked():
    assert dataset.first_release_at_or_after("3.0.4", RELS) == "3.0.5"
    assert dataset.first_release_at_or_after("3.2.0", RELS) is None


def test_resolve_reported_version():
    assert dataset.resolve_version("3.0.2", "2026-03-01T00:00:00Z", RELS) == ("3.0.2", "reported")
    assert dataset.resolve_version("2.2.2", "2026-03-01T00:00:00Z", RELS) == (None, "no_wheel:2.2.2")


def test_sample_regression_quota():
    cands = [{"number": i, "status": "eligible", "section": "Fixed regressions" if i < 12 else "Bug fixes"} for i in range(80)]
    ev, dev = dataset.sample(cands)
    assert len(ev) == 40 and len(dev) == 15
    assert sum(c["section"] == "Fixed regressions" for c in ev) >= 10
    assert not {c["number"] for c in ev} & {c["number"] for c in dev}
    assert dataset.sample(cands) == (ev, dev)  # deterministic

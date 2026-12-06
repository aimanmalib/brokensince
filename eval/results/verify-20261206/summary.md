# `brokensince verify --all`

Every arm B result the harness proved, re-run from the committed test with docker + PyPI only (no SIE key, no Claude call).
`PROVEN` = the test file is byte-identical to the recorded one and every claimed release behaves as recorded.

**48 of 48 `PROVEN`.**

| set | proven | re-run `PROVEN` |
|---|---|---|
| control-B | 11 | 11 |
| set-B | 27 | 27 |
| open-B | 10 | 10 |

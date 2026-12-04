# SIE Extract check: set, control (2026-12-04T21:24:07Z)

Model `fastino/gliner2-large-v1`, mode S; items of at most 900 characters, at most 4 per pass. Code: `brokensince/triage.py` (`_extract`, `split_items`).

| set | issues | whole text accepted | Extract worked after splitting | no Extract at all | fields from SIE |
|---|---|---|---|---|---|
| set | 40 | 24 | 16 | 0 | 33 |
| control | 20 | 12 | 8 | 0 | 14 |
| all | 60 | 36 | 24 | 0 | 47 |

Before this change an issue whose whole text was rejected had no Extract (the column «whole text accepted» is what the old code got). SIE credits charged in this check: 1119.

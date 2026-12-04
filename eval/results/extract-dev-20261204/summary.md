# SIE Extract check: dev (2026-12-04T21:22:20Z)

Model `fastino/gliner2-large-v1`, mode S; items of at most 900 characters, at most 4 per pass. Code: `brokensince/triage.py` (`_extract`, `split_items`).

| set | issues | whole text accepted | Extract worked after splitting | no Extract at all | fields from SIE |
|---|---|---|---|---|---|
| dev | 15 | 7 | 8 | 0 | 16 |
| all | 15 | 7 | 8 | 0 | 16 |

Before this change an issue whose whole text was rejected had no Extract (the column «whole text accepted» is what the old code got). SIE credits charged in this check: 335.

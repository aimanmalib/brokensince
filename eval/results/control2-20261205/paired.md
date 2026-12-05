# Control sets pooled: SIE + Claude (arm B) vs Claude alone (arm A), paired by issue

Correct = the control rule in `brokensince/metrics.py` (`control_correct`). Exact McNemar test, two-sided, on the issues where exactly one arm was right.

| Set | n | arm B correct | arm A correct | only B right | only A right | exact McNemar p |
|---|---|---|---|---|---|---|
| `control` (eval-20261205) | 20 | 12 | 9 | 5 | 2 | 0.4531 |
| `control2` (control2-20261205) | 40 | 26 | 23 | 4 | 1 | 0.3750 |
| **pooled** | 60 | 38 | 32 | 9 | 3 | 0.1460 |

Both right 29, both wrong 19.
- `control`: only B right [63757, 64047, 65518, 65676, 65804]; only A right [65375, 66009]
- `control2`: only B right [61322, 61938, 62660, 63255]; only A right [61469]

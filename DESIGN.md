# Design — BrokenSince report site

Mode: **Read** (the visitor needs to understand evidence). Build path: code-led.

Scene: a judge or maintainer reads on a laptop at a desk or on a phone in the evening, switching between the page and GitHub.
Both light and dark follow the system setting; light is the base because reports are also printed and pasted.

- **Signature element:** the release strip — one cell per pandas release (2.2.3 → latest), pass / fail / other / not run, with
  the "broken since" boundary drawn between the last good and the first broken cell. Same component on the index and on
  every case page.
- **Colour (restrained):** cool grey ground, near-black ink, one indigo accent for links/focus. Pass = deep green, fail =
  crimson, "other" = amber; each paired with a text label and a shape, never colour alone.
- **Type:** system UI stack for prose (Read mode workhorse), `ui-monospace` only for code, versions and hashes. Tabular numerals in
  tables.
- **No:** kicker labels, hero metric cards, card grids, gradient text, blur.

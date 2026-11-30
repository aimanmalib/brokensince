# Contributing

Issues and pull requests are welcome.

- `uv sync`, then `uv run pytest -q` must pass. Unit tests need no network, Docker or SIE.
- Tunable values go in `config/brokensince.toml`, interface text in `locales/en.json` and `locales/ms.json`, not in code.
- Record design decisions in `docs/02-DECISIONS.md` and measured facts in `docs/BUILD-LOG.md`.
- Never add code that posts to GitHub without a human approval step.

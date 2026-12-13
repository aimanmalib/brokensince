# BrokenSince — final round kit

This folder holds the material for the live final of the Infer-a-thon with Superlinked (Track 2).
It sits next to the submitted material and does not replace it: `deck/`, `docs/deck.pdf`, `video/`,
`site/` and `eval/` stay exactly as they were handed in.

| Path | What it is |
|---|---|
| `deck.pdf`, `deck/` | Eight-slide deck for a five-minute talk: problem, live demo, numbers, safety, why, next steps |
| `FAQ.md` | One short answer per likely question (G1–G8), each with a file and line reference or a URL |
| `evidence/` | Fresh proof: the signed image (digest + attestation) and a re-run of `brokensince verify --all` on a clean machine |
| `media/` | A silent product tour (site pages + the recorded `docker run`), the shot list and the script that records it |

Every number in this folder comes from a file in this repository; `FAQ.md` and the deck cite the file.
Files appear here as each part is finished.

## Rebuild

Deck (the repo's deck engine refuses numbers that no source file contains; it writes to a temporary folder):

```sh
python3 -P -E ~/hackathon/pakej dek . --kandungan final/deck/kandungan.json \
  --tema brokensince/templates/style.css --kering
```

Copy its `deck/index.html`, `deck/meta.json`, `deck/JANA.json` to `final/deck/` and `docs/deck.pdf` to `final/deck.pdf`.

Product tour (Playwright Chromium at 1920×1080, captions drawn in the page, no audio track):

```sh
uv run python final/media/record_tour.py final/media/ui-tour.json final/media/ui-tour.mp4
```

Image check, no clone and no key needed:

```sh
gh attestation verify oci://ghcr.io/aimanmalib/brokensince:latest -R aimanmalib/brokensince
docker run --rm --network none ghcr.io/aimanmalib/brokensince
```

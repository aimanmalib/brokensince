# PELAN — D366: buang pendedahan AI sukarela dari bahan hantar BrokenSince (Infer-a-thon)

**Matlamat (bahasa pemilik).** Entri sudah dihantar; sebelum ia beku pada **Khamis 10 Dis 2026 01:30 MYT**, bahan dalam repo
(README, sari kata video, dek) tidak lagi mengandungi pendedahan AI yang tidak diminta peraturan (D366, pemilik 7 Dis 17:03 MYT).
Perihal produk kekal: BrokenSince ialah ejen yang memakai model SIE dan Claude Sonnet sebagai model penaakulan — itu ciri produk
yang acara (Track 2 «Agentic Engineering») minta, bukan pendedahan alat pembinaan.

Projek autopilot: `brokensince-d366-sapu` (kerja #6708, rancang-6708). Repo: `~/brokensince`. Slug entri:
`2026-infer-a-thon-with-superlinked-geek-room-agentic-`.

## ⭐ MULA DI SINI — keadaan

P1 ✅ (9 Dis 12:30 MYT): bendera `tema_ai` (hackathon `17fada82`), AI_USAGE.md dibuang, README + sari kata kiu 56 disunting, D48.
P2 ✅ (9 Dis 12:35 MYT): dek dibina semula tanpa «Claude Code» (12 slaid), ayat dek dalam D48. **Pelan SELESAI** — baki = §Baki (sesi tangan).

## Fakta diukur oleh perancang (9 Dis 2026, 11:17–11:45 MYT) — pembina TIDAK mengukur semula

1. `gilap fasa ~/brokensince` rc 0 — «boleh diubah: tetingkap rasmi terbuka hingga tutup 2026-12-09 17:30Z». Repo bersih, HEAD `2e8923a`.
2. `entri.json`: `status` dihantar (6 Dis 19:54 MYT), `syarat_wajib` 17 item, **tiada** item berjenis (`pendedahan_ai`/`tema_ai`);
   `SYARAT.md` «polisi penggunaan AI» = TIDAK DIJUMPAI; `data/semakan.json polisi_ai` = tiada; `docs/hantar/` tiada dalam repo.
   ⇒ Tiada pendedahan AI WAJIB. Tiada ayat pendedahan ditulis semula.
3. Panduan rasmi acara (`https://docs.google.com/document/d/1WWQrRUKV_aTIXQmEFK6JAyJlaMu_EO0FhKWhgwlS-L8/export?format=txt`,
   cache `~/hackathon/state/sumber-rasmi/db76cb0b….txt`, diambil semula `radar.ambil` 9 Dis) mengandungi VERBATIM, di bawah
   «Track 2: Agentic Engineering»: **«Your frontier LLM can do the planning and reasoning.»** (dan baris 4: «You can also bring the
   frontier LLM you like best.»). Ini padan `data/dedah-ai.json jenis.tema_ai` («trek / kriteria / penaja acara memang tentang AI —
   produk boleh menyebut AI/ejen/model sebagai ciri»), corak yang sama D425 (aevum) dan D426 (6 entri ejen).
4. `gerbang-hantar.sh <slug>` dari `~/hackathon` (semua repo): GAGAL 13; bahagian brokensince = `teks:ai_sukarela` README.md 30 baris ·
   README.ms.md 16 · AI_USAGE.md 3 · video/demo.srt 6 + `teks:ai_usage_sukarela` AI_USAGE.md.
5. **Simulasi** (salinan `entri/` dengan bendera tema_ai, `HACKATHON_ENTRI=<salinan>`, cwd `~/brokensince`): `GAGAL 4 · AMARAN 6 ·
   LANGKAU 1 · LULUS 67`, rc 1 — baki GAGAL hanya:
   - `README.md:287` [dedah] «Use the tools from Claude Code: `claude mcp add …`»
   - `AI_USAGE.md:17` [dedah] «The MCP clip is a real headless Claude Code session …» + `teks:ai_usage_sukarela` (fail wujud)
   - `video/demo.srt:223` (kiu 56) [dedah] «Here Claude Code calls them itself: it»
   Semua baris «Claude» lain (lengan A «Claude alone» vs B «SIE + Claude» = nombor yang peraturan minta, «A number you measured (e.g.
   with and without your SIE models …)») LULUS di bawah tema_ai. Tiada label suara klon / «not a programmer» / imej AI dalam repo.
6. Rujukan AI_USAGE.md: hanya `tests/test_video_claims.py:50–58` (membaca fail itu) + `docs/02-DECISIONS.md` (sejarah, tidak disunting).
   Tiada pautan README/README.ms/site/dek ke AI_USAGE.md.
7. Dek: `deck/kandungan.json:211` «uv run brokensince mcp: the same tools for Claude Code over stdio (…)» → `docs/deck.pdf` + `deck/index.html`.
   Gerbang D366 tidak mengimbas baris JSON (baris bermula `"` = petikan), tetapi dek tersenarai dalam D366. Bina semula:
   `python3 -P -E ~/hackathon/pakej dek .` (Chromium hos; cara D45). `tests/test_deck.py` menuntut sha `deck/JANA.json` = kandungan.json.
8. Video/kad: `video/filem.json t_mcp` «Claude Code, calling the same tools over MCP» dan narasi `video/skrip.json` («Here Claude Code calls
   them itself») sudah DIBAKAR dalam `demo.mp4` + salinan YouTube yang borang guna. Entri DIHANTAR dan tutup < 24 j ⇒ video TIDAK dibina
   / dimuat naik semula (baki, sesi tangan). Kad akhir: tiada sebutan AI.
9. `tests/test_video_claims.py tests/test_deck.py`: 25 lulus atas `git archive HEAD` (2.7 s).

## Keputusan

- **K1 — bendera `tema_ai`** atas petikan fakta 3 melalui CLI rasmi (`entri.py syarat … tambah … --jenis tema_ai`, komit `entri:` sendiri
  dalam `~/hackathon`). Menyimpang daripada ayat kerja «izin = tiada»: ayat itu menyatakan keadaan data ketika sapu; sapu D426 P7
  terlepas entri ini, dan tanpa bendera semua sebutan model produk (30 baris README, 6 baris sari kata yang sama dengan audio video
  yang sudah dihantar) mesti dibuang — mengurangkan peluang menang, bertentangan dengan tujuan D366. `pendedahan_ai` TIDAK ditanda.
- **K2 — tiada ayat ganti palsu.** Hanya tiga suntingan teks: «Claude Code» → «any MCP client» (README, dek) / «Claude» (sari kata
  kiu 56 — Claude ialah model yang memanggil alat dalam rakaman itu; masa kiu tidak berubah). AI_USAGE.md dibuang tanpa pengganti;
  jadual «Models used» README sedia ada kekal sebagai perihal produk.
- **K3 — video, borang, siaran (release) asset, YouTube tidak disentuh.** Baki direkod untuk sesi tangan (di bawah).

`keputusan cari pendedahan AI tema_ai` → hackathon#D375, #D396, #D415, #D418, #D434 (ikut); D425 + D426 (corak bendera tema_ai, diikut);
D438 (cetus kerja ini). Projek ini MENINDIH dalam repo: **D30** (bahagian «README, README.ms and AI_USAGE quote those counts» —
AI_USAGE tiada lagi). Repo `~/munim` (entri sama, kerja #6709) BUKAN skop; bendera K1 dikongsi entri (idempoten — `sudah ada` = teruskan).

## Rujukan

Pindaan kecil (2 potongan, kerja pembaikan teks entri) — dikecualikan `rancang_rujukan`. Sumber: peraturan rasmi acara (fakta 3),
`~/hackathon/data/dedah-ai.json`, `~/hackathon/hantar/dedah_ai.py`, preseden `~/ops/autopilot/projek/hackathon-aevum-tema-ai/`.

## Kemajuan

| # | Potongan | Siapa | Status | Bukti untuk ✅ |
|---|---|---|---|---|
| P1 | [hos] Bendera tema_ai + buang pendedahan sukarela repo (K1, K2): `gilap fasa` rc 0 dahulu · `cd ~/hackathon && HACKATHON_STATE=$HOME/hackathon/state python3 -E entri.py syarat 2026-infer-a-thon-with-superlinked-geek-room-agentic- tambah "Your frontier LLM can do the planning and reasoning." --url 'https://docs.google.com/document/d/1WWQrRUKV_aTIXQmEFK6JAyJlaMu_EO0FhKWhgwlS-L8/export?format=txt' --jenis tema_ai` (tiada AMARAN; «sudah ada» = OK) · `git rm AI_USAGE.md` + `tests/test_video_claims.py` berhenti membaca fail itu (buang `usage` + assert-nya, docstring) · `README.md:287` → «Use the tools from any MCP client, for example: `claude mcp add …`» (arahan sama) · `video/demo.srt` kiu 56 «Here Claude Code calls them itself: it» → «Here Claude calls them itself: it» (JANGAN jalankan `video/srt.py`, D46) · rekod **D48** dalam `docs/02-DECISIONS.md` (Menindih: D30 bahagian AI_USAGE; baki §Baki) · blok baki dalam `NEXT.md` (tidak dijejak git — tulis juga) | agen | ✅ 9 Dis: `senarai` #19 `[disahkan] {tema_ai}` (hackathon `17fada82`) · gerbang-hantar `GAGAL 0`, rc 0 · pytest 25 lulus · D48 | `entri.py syarat <slug> senarai` menunjukkan `[disahkan] {tema_ai}` · `gerbang-hantar.sh <slug>` dari `~/brokensince`: tiada `GAGAL teks:ai_*`, rc 0 · `uv run --frozen pytest -q tests/test_video_claims.py tests/test_deck.py` lulus · hash komit `entri:` ~/hackathon dalam D48 |
| P2 | [hos] Dek tanpa «Claude Code»: `deck/kandungan.json:211` «for Claude Code over stdio» → «for any MCP client over stdio» · `python3 -P -E ~/hackathon/pakej dek .` (bina semula `docs/deck.pdf`, `deck/index.html`, `deck/JANA.json`) · `pdftotext docs/deck.pdf -` tiada «Claude Code», 12 slaid · `tests/test_deck.py` lulus · tambah ayat dek dalam D48. Gagal bina dua kali = potong skop: pulihkan kandungan.json ke BASE, rekod baki dek dalam D48 + NEXT, tanda ✅ «dipotong» dengan sebab | agen | ✅ 9 Dis: PDF 12 slaid, 0 «Claude Code» (pypdf) · sha kandungan = JANA.json · pytest 25 lulus · gerbang-hantar `GAGAL 0`, rc 0 · D48 | `git grep -n "Claude Code" HEAD -- deck docs/deck.pdf` kosong (atau baris «dipotong» D48) · sha kandungan = `deck/JANA.json` · gerbang-hantar tiada `GAGAL teks:ai_*` |

Perlu pemilik: **tiada**. (Muat naik semula video / borang = sesi tangan, bukan pemilik — lihat §Baki; ayat kerja: tiada soalan pemilik.)

## Baki untuk sesi tangan (direkod D48 + NEXT.md; projek ini TIDAK melakukannya)

- Video `demo.mp4` / YouTube `https://youtu.be/_Jm30l25yRs`: kad `t_mcp` «Claude Code, calling the same tools over MCP» + narasi
  «Here Claude Code calls them itself» kekal dalam video yang dihantar (tutup < 24 j; D366: video yang dihantar tidak dibina semula).
- Aset siaran `demo-20261201` (`demo.srt`, dek) di GitHub tidak dimuat naik semula.
- Borang Geek Room: tidak disentuh (draf `~/hackathon/entri/<slug>/BORANG-DRAF.md` LULUS di bawah tema_ai).
- `site/` (laman produk, dijana `brokensince/cli.py`) menyebut Claude Code sebagai klien MCP — kod produk, bukan skop D366.

## Skop / bukan skop

Skop: `AI_USAGE.md` (buang), `README.md`, `video/demo.srt`, `tests/test_video_claims.py`, `deck/` + `docs/deck.pdf`, `docs/02-DECISIONS.md`,
PELAN ini, `NEXT.md` (tidak dijejak) + satu perintah `entri.py syarat` dalam `~/hackathon`.
Bukan skop: sejarah komit, tetapan YouTube, kod produk (`brokensince/`, `site/`), status entri, Submit, `~/munim`, `video/*.json`, binaan video.

## Undur

- K1: `cd ~/hackathon && python3 entri.py syarat 2026-infer-a-thon-with-superlinked-geek-room-agentic- buang <n>` (n dari `senarai`).
- Repo: `git revert <komit P1/P2>` (sebelum tutup sahaja; selepas tutup repo BEKU).

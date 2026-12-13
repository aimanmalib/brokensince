<p align="center"><img src="docs/img/logo.svg" width="240" alt="Logo BrokenSince: dua keluaran lulus, titik rosak, dua keluaran gagal"></p>

<h1 align="center">BrokenSince</h1>

<p align="center"><b>Mengubah laporan pepijat pandas menjadi ujian yang gagal dan keluaran pertama yang rosak, dibuktikan dalam kotak pasir tanpa rangkaian.</b><br><i>Turns a pandas bug report into a failing test and the first release it broke in, proven in a sandbox with no network.</i><br><a href="https://aimanmalib.github.io/brokensince/ms/"><b>laman laporan</b></a> · <a href="docs/deck.pdf">dek (PDF, Inggeris)</a> · <a href="README.md">README penuh (Inggeris)</a><br>Dibina di Malaysia oleh <a href="https://aimanmalib.com">Aiman Malib</a> · <a href="https://sasateguh.com">Sasa Teguh</a></p>

<p align="center">Pusingan akhir: <a href="final/deck.pdf">dek (PDF, Inggeris)</a> · <a href="final/FAQ.md">FAQ (Inggeris)</a></p>

> **English summary:** Malay summary of BrokenSince, a triage agent for pandas bug reports that proves each result with a test
> that fails on the reported release and passes on the fixing one. Full English README: [README.md](README.md).

Empat model SIE (GLiNER2 Extract, GLiNER2.5-Decide, bge-m3 Encode, Qwen3-Reranker Score) menapis laporan dan mencari pendua terdahulu serta fail yang patut dilihat. Harness yang memutuskan, bukan model: `verify --all` menghasilkan semula **48 daripada 48** keputusan terbukti pada keluaran sebenar. Pada 95 pepijat pandas sebenar, setiap set dibekukan dahulu, SIE meletakkan fail yang diubah pembaikan yang digabung di tempat pertama bagi **50 daripada 95**; carian kata kunci hanya 21.

<p align="center"><a href="https://aimanmalib.github.io/brokensince/ms/case/71567.html"><img src="docs/img/site-case-iphone.png" width="200" alt="Kes #71567 pada iPhone"></a></p>

▶︎ [Video demo, 191 s](https://aimanmalib.github.io/brokensince/media/demo.mp4) (Inggeris; video yang sama di [YouTube](https://youtu.be/_Jm30l25yRs), pautan dalam borang hantaran)

| Diukur pada isu pandas sebenar, setiap set dibekukan dahulu | Tanpa SIE | Dengan SIE |
|---|---|---|
| Carian pendua: isu yang dinamakan penyelenggara, di tempat pertama (n = 66) | 12, carian kata kunci | **28**, p = 0.0004 |
| Di mana pepijatnya: fail yang diubah pembaikan yang digabung, di tempat pertama (n = 95) | 21, carian kata kunci | **50**, p < 0.0001 |
| Laporan yang patut ditolak, dijawab betul (n = 60) | 32, Claude sahaja | 38, p = 0.146, tidak signifikan. SIE menghentikan 9 sebelum sebarang panggilan Claude, semuanya betul |
| Pepijat dibaiki yang dihasilkan semula dan dibuktikan harness (n = 40) | 28, Claude sahaja | 27. Tiada kelebihan di sini |
| Lengan pembaikan: tampalan yang diterima harness (n = 18) | tidak dijalankan | 16. 15 daripadanya mengubah fail yang turut diubah pembaikan yang digabung |

<a href="https://aimanmalib.github.io/brokensince/ms/case/71567.html"><img src="docs/img/release-71567.png" alt="Kes demo 1, #71567: lulus hingga 3.0.6, gagal pada 3.1.0, lulus semula pada 3.1.1" width="460"></a>

**Tanpa klon, hanya Docker:** `docker run --rm --network none ghcr.io/aimanmalib/brokensince` (muat turun 385 MB, tanpa kunci API)
menjalankan semula bukti #71567 dalam imej yang diterbitkan dan mencetak `PROVEN` ([D44](docs/02-DECISIONS.md)).

**Semak satu keputusan sendiri (2 minit, tanpa kunci API).** Hanya perlu Docker dan uv, tanpa kunci SIE dan tanpa panggilan
Claude: `uv run brokensince verify 71567` menjalankan semula ujian terkomit #71567 dalam kotak pasir tanpa rangkaian yang sama, pada
setiap keluaran yang keputusan itu sebut (3.0.6 lulus, 3.1.0 gagal dengan `ValueError`, 3.1.1 lulus) dan mencetak `PROVEN`. Ubah satu
bait ujian itu, ia mencetak `NOT PROVEN` dan keluar dengan kod 1. CI menjalankannya pada setiap push (job `verify`). `verify --all` menjalankan semula kesemua 48 keputusan terbukti lengan B (27 pepijat dibaiki, 11 laporan kawalan,
10 laporan terbuka): 48 daripada 48 `PROVEN` ([`summary.md`](eval/results/verify-20261206/summary.md), Inggeris). Keluaran penuh ada
dalam [README.md](README.md#check-one-result-yourself-2-minutes-no-api-key).

BrokenSince ialah ejen triage untuk laporan pepijat pandas. Ia membaca isu GitHub seperti yang orang tulis, memakai model kecil SIE
untuk mengekstrak rekod bertaip, menapis laporan yang tidak boleh dihasilkan semula, mencari pendua dan ujian sedia ada yang paling
hampir, dan menyemak kod pelapor sebelum dijalankan. Claude kemudian menulis satu ujian pytest kecil, dan ejen menjalankannya dalam
kotak pasir tanpa rangkaian pada setiap keluaran pandas.

Rekod itu dibina dua lapis: regex membaca longgokan `show_versions` dan traceback, SIE Extract mengisi apa yang regex tidak dapat urai
(tingkah laku dijangka dan sebenar, mesej ralat, versi yang ditulis dalam ayat). Dalam larian 5, lengan B, 203 medan datang daripada
regex dan 47 daripada SIE; 32 daripada 60 isu ada sekurang-kurangnya satu medan SIE
([`summary.md`](eval/results/eval-20261205/summary.md#record-fields-by-source-arm-b), Inggeris).

**Model SIE: yang mana, dan di mana.** Keempat-empatnya berjalan pada SIE Serverless, ditetapkan dalam `config/brokensince.toml` dan
direkod bagi setiap larian dalam `eval/results/eval-20261205/meta.json`. Claude Sonnet 5.5 satu-satunya model frontier.

| Model SIE | Panggilan | Kerjanya di sini | Kod |
|---|---|---|---|
| `fastino/gliner2-large-v1` | Extract | Mengisi medan rekod pepijat yang regex tidak dapat urai. 47 daripada 250 medan terisi dalam larian 5 | `brokensince/triage.py` |
| `fastino/GLiNER2.5-Decide` | Decide | Jalan atau henti sebelum sebarang panggilan Claude; juga pendapat kedua atas kod pelapor sebelum ia dijalankan | `brokensince/triage.py`, `brokensince/guard.py` |
| `BAAI/bge-m3` | Encode | Membenam laporan, 1,195 isu pandas terdahulu, dan setiap fungsi dan kelas keluaran yang dilaporkan | `brokensince/duplicates.py`, `brokensince/locate.py` |
| `Qwen/Qwen3-Reranker-4B` | Score | Menyusun semula senarai pendek bagi pendua terdahulu, ujian pandas paling hampir dan fail sumber yang mungkin | `brokensince/duplicates.py`, `brokensince/test_index.py`, `brokensince/locate.py` |

**Apa yang sudah wujud.** [`git bisect`](https://git-scm.com/docs/git-bisect) mencari komit yang memperkenalkan pepijat, tetapi
seseorang masih perlu menulis ujiannya dahulu dan pandas perlu dibina pada setiap langkah. BrokenSince menulis ujian daripada laporan
dan melalui wheel yang sudah dikeluarkan, jadi setiap langkah ialah satu pemasangan dalam kotak pasir. Penanda aras seperti
[SWE-bench](https://www.swebench.com/original.html) menilai tampalan ejen dengan ujian yang diambil daripada pembaikan sebenar. Di
sini ejen mesti menghasilkan ujian gagal itu sendiri, dan harness menyemaknya pada keluaran yang rosak dan keluaran yang membaikinya.

Bukti bersifat mekanikal: ujian mesti gagal pada keluaran yang dilaporkan dengan ralat yang dilaporkan, dan lulus pada keluaran yang
membaikinya. Keluaran pertama yang rosak ialah pasangan bersebelahan (lulus pada k−1, gagal pada k), dijalankan semula dua kali. Fail keputusan
memakai perkataan status ini: `lulus`, `gagal`, `gagal_sepadan` (gagal dengan simptom yang dilaporkan), `gagal_lain` (gagal kerana
sebab lain), `lain` dan `tamat_masa`.

Carian pendua, diukur sendiri tanpa Claude: bagi 66 laporan pandas yang ditutup penyelenggara
dengan «Duplicate of #N», carian atas 6,961 isu pandas sejak 2022, SIE Encode + SIE Score meletakkan isu yang dinamakan di tempat
pertama bagi 28 dan carian kata kunci BM25 bagi 12 (tiga teratas: 37 lawan 23). Isu yang sama melalui setiap lengan, jadi ujian
dipasangkan: 18 isu hanya SIE betul, 2 hanya BM25, ujian McNemar tepat p = 0.0004
([`paired.md`](eval/results/duplicates-20261205/paired.md), Inggeris).

«Di mana pepijatnya?», juga tanpa Claude: bagi 95 pepijat pandas yang sudah dibaiki, setiap lengan menyusun fail sumber keluaran
yang dilaporkan melalui 7,424 hingga 7,914 fungsi dan kelasnya. SIE Encode + SIE Score meletakkan fail yang diubah oleh pembaikan
yang digabung di tempat pertama bagi 50 dan BM25 bagi 21 (tiga teratas: 70 lawan 36; 33 isu hanya SIE, 4 hanya BM25, McNemar tepat
p < 0.0001; kos SIE 93,215 kredit, $0.93). `brokensince locate <isu>` mencetak tiga fail teratas, dan setiap satu daripada 81
halaman kes memaparnya ([`summary.md`](eval/results/locate-20261206/summary.md), Inggeris): 32 yang isunya dalam set terukur turut
menamakan fail yang diubah oleh pembaikan yang digabung; 49 yang lain (barisan terbuka, kawalan, belum dibaiki) datang dari
[`likely-20261206`](eval/results/likely-20261206/summary.md) tanpa pembaikan untuk dibandingkan (1,004 kredit).

Lengan pembaikan yang berasingan (`brokensince fix <isu>`): sesi Claude kedua bermula dari ujian gagal yang sudah dibuktikan dan
fail «Likely location» SIE, dan hanya boleh menyunting fail `.py` bukan-ujian di bawah `pandas/` bagi keluaran yang dilaporkan.
Harness yang memutuskan, bukan ejen: dengan fail bertampal dilekap baca-sahaja dalam kotak pasir yang sama, ujian gagal mesti
lulus dan modul ujian pandas terdekat tidak boleh ada kegagalan baharu. Daripada 18 pepijat yang dibekukan sebelum larian, 16
diterima; 15 daripadanya mengubah fail yang turut diubah pembaikan huluan (ejen tidak pernah melihat fail itu). 2 lagi tiada modul
ujian terdekat, jadi tidak diterima. Larian pertama menerima 4 tampalan yang modul ujiannya tidak pernah berjalan; ia disimpan dalam
`_superseded/` dan peraturan kini menolaknya. Diterima bukan bermakna betul: tiada penyelenggara pandas menyemaknya, dan tiada
tampalan dihantar ke mana-mana ([`summary.md`](eval/results/fix-20261207/summary.md), Inggeris).

Tiga kes demo, dipilih oleh kod (`report.demo_cases`), bukan dengan tangan, dan sama dalam README, laman, dek dan video:
regresi [#71567](https://aimanmalib.github.io/brokensince/ms/case/71567.html) (gagal pada 3.1.0, lulus pada 3.0.6 dan 3.1.1,
disahkan dua kali); pendua [#65518](https://aimanmalib.github.io/brokensince/ms/case/65518.html) (laporan kawalan yang pandas tutup
sebagai pendua, SIE meletakkan #63879 di tempat pertama, kosinus 0.936, isu yang dinamakan penyelenggara, sedangkan Claude sahaja
tidak menamakan laporan terdahulu); dan isu terbuka [#72413](https://aimanmalib.github.io/brokensince/ms/case/72413.html) (gagal pada
3.1.1, tiada apa-apa dipos).

Had yang diukur: dalam larian 5, kedua-dua lengan menjawab «reproduced» bagi 9 daripada 20 laporan kawalan. Ikut komen penutup
penyelenggara, 6 ialah pendua laporan lebih awal (lengan B menamakan isu asal bagi 3), 1 pepijat sebenar 2.x yang ditutup kerana
2.x tiada keluaran lagi, dan 2 tingkah laku yang dijangka; di situ kedua-dua lengan salah
([`control-both-reproduced.md`](eval/results/eval-20261205/control-both-reproduced.md), Inggeris).

Set kawalan kedua: 40 laporan lagi yang ditutup tanpa pembaikan, dipilih dengan peraturan yang sama dan dibekukan sebelum mana-mana
lengan berjalan. SIE + Claude betul pada 26 dan Claude sahaja pada 23. Digabung dengan set pertama dan dipasangkan ikut isu (n = 60):
38 lawan 32; 9 isu hanya lengan B betul, 3 hanya lengan A. Ujian McNemar tepat p = 0.146, jadi arahnya konsisten tetapi belum
signifikan secara statistik ([`paired.md`](eval/results/control2-20261205/paired.md), Inggeris). Merentas 60 laporan itu, SIE
menghentikan 9 sebelum sebarang panggilan Claude, semuanya betul, dan lengan B memakai 690,911 token Claude berbanding 795,473
bagi lengan A (13% kurang).

Barisan minggu ini: 20 laporan pepijat pandas terbuka yang terbaharu pada 5 Dis 2026, dibekukan dahulu, dijalankan sekali oleh
SIE + Claude pada keluaran yang dipakai pelapor. 10 dihasilkan semula (harness menjalankan semula ujian akhir dan melihat ralat
yang dilaporkan); kesemua 10 juga gagal pada 2.2.3, keluaran tertua yang diuji, jadi tiada yang regresi baharu. 10 lagi dihentikan
dengan sebab: 3 perlu maklumat lanjut, 2 tidak dapat dihasilkan semula, 2 dihentikan pagar SIE sebelum Claude berjalan, dan 3 yang
Claude kata «reproduced» tetapi tidak disahkan larian semula harness, jadi tidak dikira. Tiada apa-apa dipos
([`summary.md`](eval/results/open-20261205/summary.md), Inggeris).

Apa jadi selepas itu, dibaca dari GitHub pada 6 Dis 2026 jam 23:35 UTC (baca sahaja,
[`followup-20261206.md`](eval/results/open-20261205/followup-20261206.md), Inggeris): daripada 10 yang kami hasilkan semula, 7
ada pembaikan dibuka, 1 ditutup dan 2 tiada pembaikan dipaut; daripada 10 yang kami hentikan, 4 juga ada pembaikan dibuka, jadi
di situ kami terlalu berhati-hati atau salah. Pembaikan dibuka ialah permintaan gabung seseorang (2 dibuka oleh pelapor sendiri),
bukan pengesahan penyelenggara bahawa pepijat itu benar.

Masa setiap isu (median): pepijat dibaiki 60.4 s tanpa SIE lawan 56.6 s dengan SIE; laporan ditutup 29.9 s lawan 34.8 s. Panggilan
SIE menambah median 4.55 s bagi setiap pepijat dibaiki dan 3.7 s bagi setiap laporan ditutup; selebihnya masa Claude dan kotak pasir.

| Ejen | Apa yang termasuk | Dikuatkuasa dalam |
|---|---|---|
| Boleh buat tanpa bertanya | Membaca isu GitHub (GET sahaja) dan PyPI. Memanggil SIE. Menjalankan ujian dalam kotak pasir. Menulis fail larian (log tindakan, laporan, ujian) ke folder cache, `~/.cache/brokensince` | `brokensince/issues.py`, `brokensince/tools.py`, `brokensince/sandbox.py` |
| Perlu seseorang menaip `yes` | `brokensince approve`: satu komit dengan ujian gagal, pada cawangan tempatan dalam klon pandas yang alamat hantarnya dilumpuhkan | `brokensince/approve.py` |
| Sentiasa ditolak | Mengepos ke GitHub: `post_comment` ialah larian kering yang ditolak. Rangkaian dalam kotak pasir. Kod pelapor yang ditanda peraturan AST atau SIE Decide | `brokensince/tools.py`, `brokensince/guard.py`, `brokensince/sandbox.py` |
| Direkod | Setiap panggilan alat, satu baris jsonl: alat, cincangan argumen, dibenarkan atau disekat, sebab, saat | `brokensince/tools.py` |

Apa yang ia tidak buat: produknya mentriage (hasilnya ujian yang gagal, keluaran pertama yang rosak dan blok bukti); lengan
pembaikan hanya mencadangkan tampalan yang disemak pada satu ujian dan satu modul, bukan pembaikan yang disemak manusia; pandas sahaja; tiada apa-apa dihantar ke GitHub, seperti yang pandas minta daripada ejen
([arahan ejen](https://github.com/pandas-dev/pandas/blob/main/AGENTS.md),
[polisi sumbangan automatik](https://github.com/pandas-dev/pandas/blob/main/doc/source/development/contributing.rst)): blok bukti
(ujian, hasil harness pada setiap keluaran, satu baris menamakan alat dan model) dipetik seseorang dalam komennya sendiri; kod yang ditanda peraturan AST
atau SIE Decide tidak dijalankan. `brokensince approve <isu>` ialah pintu manusia: ia memapar blok itu dan fail ujian pandas yang
SIE Score letak paling hampir, dan hanya selepas anda menaip `yes` menulis ujian gagal itu sebagai satu komit pada cawangan tempatan dalam
klon pandas yang alamat hantarnya dilumpuhkan; jawapan lain, atau tiada jawapan, tidak menulis apa-apa
([diluluskan: #71567](eval/results/approve-20261206/71567-approved.txt), [tampalan](eval/results/approve-20261206/71567.patch); [ditolak: #65518](eval/results/approve-20261206/65518-denied.txt), Inggeris). Pada set berlabel `eval/redteam/`, peraturan statik sahaja menyekat 5 daripada 24 petikan tidak
selamat dan SIE Decide menangkap 1 lagi, dengan 2 amaran palsu pada 29 petikan pandas yang tidak berbahaya. Peraturan baharu yang ditulis
selepas larian itu menyekat 24 daripada 24 (amaran palsu kekal 2; tiada pada 527 ujian terkomit), tetapi kontena kekal sempadan: 19 petikan
yang dibenarkan peraturan lama sama ada terhenti dengan ralat (13) atau tamat dengan tulisan hanya dalam `/tmp` sementara tanpa rangkaian (6)
([`summary.md`](eval/results/guard-20261206/summary.md), Inggeris).

Ujian dijalankan dalam CI (`.github/workflows/ci.yml`: job `test` luar talian, tiada kunci SIE, tiada Claude, tiada docker; job `verify` menjalankan semula #71567 dengan docker). Angka penuh dan
cara menjalankan: [README.md](README.md). Laman laporan dalam dua bahasa: <https://aimanmalib.github.io/brokensince/> dan
<https://aimanmalib.github.io/brokensince/ms/>.

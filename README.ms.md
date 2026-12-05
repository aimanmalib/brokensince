# BrokenSince: ringkasan Bahasa Melayu

BrokenSince ialah ejen triage untuk laporan pepijat pandas. Ia membaca isu GitHub seperti yang orang tulis, memakai model kecil SIE
untuk mengekstrak rekod bertaip, menapis laporan yang tidak boleh dihasilkan semula, mencari pendua dan ujian sedia ada yang paling
hampir, dan menyemak kod pelapor sebelum dijalankan. Claude kemudian menulis satu ujian pytest kecil, dan ejen menjalankannya dalam
kotak pasir tanpa rangkaian pada setiap keluaran pandas.

Bukti bersifat mekanikal: ujian mesti gagal pada keluaran yang dilaporkan dengan ralat yang dilaporkan, dan lulus pada keluaran yang
membaikinya. Keluaran pertama yang rosak ialah pasangan bersebelahan (lulus pada k−1, gagal pada k), dijalankan semula dua kali.

Had yang diukur: dalam larian 5, kedua-dua lengan menjawab «reproduced» bagi 9 daripada 20 laporan kawalan. Ikut komen penutup
penyelenggara, 6 ialah pendua laporan lebih awal (lengan B menamakan isu asal bagi 3), 1 pepijat sebenar 2.x yang ditutup kerana
2.x tiada keluaran lagi, dan 2 tingkah laku yang dijangka; di situ kedua-dua lengan salah
([`control-both-reproduced.md`](eval/results/eval-20261205/control-both-reproduced.md), Inggeris).

Carian pendua diukur sendiri (tanpa Claude): bagi 66 laporan pandas yang ditutup penyelenggara dengan «Duplicate of #N», SIE
Encode + SIE Score meletakkan isu yang dinamakan di tempat pertama bagi 28 (carian kata kunci BM25: 12) dan dalam tiga teratas
bagi 37 (BM25: 23) ([`summary.md`](eval/results/duplicates-20261205/summary.md), Inggeris).

Tiada apa-apa dihantar ke GitHub: draf balasan menunggu kelulusan manusia. Angka penuh dan cara menjalankan: [README.md](README.md).
Laman laporan ada dalam dua bahasa (`site/` dan `site/ms/`).

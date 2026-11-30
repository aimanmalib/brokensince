# BrokenSince: ringkasan Bahasa Melayu

BrokenSince ialah ejen triage untuk laporan pepijat pandas. Ia membaca isu GitHub seperti yang orang tulis, memakai model kecil SIE
untuk mengekstrak rekod bertaip, menapis laporan yang tidak boleh dihasilkan semula, mencari pendua dan ujian sedia ada yang paling
hampir, dan menyemak kod pelapor sebelum dijalankan. Claude kemudian menulis satu ujian pytest kecil, dan ejen menjalankannya dalam
kotak pasir tanpa rangkaian pada setiap keluaran pandas.

Bukti bersifat mekanikal: ujian mesti gagal pada keluaran yang dilaporkan dengan ralat yang dilaporkan, dan lulus pada keluaran yang
membaikinya. Keluaran pertama yang rosak ialah pasangan bersebelahan (lulus pada k−1, gagal pada k), dijalankan semula dua kali.

Tiada apa-apa dihantar ke GitHub: draf balasan menunggu kelulusan manusia. Angka penuh dan cara menjalankan: [README.md](README.md).
Laman laporan ada dalam dua bahasa (`site/` dan `site/ms/`).

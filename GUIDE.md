# Panduan menjalankan Finance Tracker

Proyek ini menggunakan Python 3.11. Setelah mengunduh repositori dari GitHub, ekstrak ZIP jika perlu. Di VS Code, buka folder yang berisi `main.py`, `terminal.py`, dan `requirements.txt`, lalu pilih **Terminal → New Terminal**. Contoh di bawah menggunakan PowerShell pada Windows.

## 1. Menjalankan eksperimen di terminal

Untuk mengukur waktu Bubble Sort, cukup gunakan Python. Jalankan:

```powershell
py -3.11 terminal.py
```

Secara bawaan, program menguji kedua algoritma pada data acak berukuran 1, 10, 20, 100, dan 1000. Setiap baris menampilkan ukuran masukan serta waktu iteratif dan rekursif dalam milidetik. Angka yang ditampilkan adalah median dari lima pengukuran setelah satu kali pemanasan.

Untuk memilih sendiri ukuran, algoritma, dan susunan data:

```powershell
py -3.11 terminal.py --ukuran 10 100 1000 --algoritma "Compare Both" --kasus Random
```

| Opsi | Nilai yang diterima |
| --- | --- |
| `--ukuran` | Satu atau beberapa bilangan bulat dari 1 sampai 1000, dipisahkan spasi |
| `--algoritma` | `Iterative`, `Recursive`, atau `"Compare Both"` |
| `--kasus` | `Ascending` (terurut naik), `Random` (acak), atau `Descending` (terurut turun) |

Untuk membandingkan pengaruh susunan data, ulangi perintah dengan ukuran yang sama dan ganti nilai `--kasus`.

## 2. Menjalankan aplikasi web

Pada penggunaan pertama, buat lingkungan Python dan pasang dependensi dari folder proyek.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Setiap kali ingin membuka aplikasi, jalankan:

```powershell
.\.venv\Scripts\python.exe main.py
```

Buka [http://127.0.0.1:8080](http://127.0.0.1:8080) di browser. Pilih **Catat pengeluaran** untuk melihat transaksi atau **Lihat langkah** untuk membuka visualisasi Bubble Sort. Biarkan terminal terbuka selama aplikasi digunakan. Tekan **Ctrl+C** di terminal untuk menghentikannya.

**Catatan untuk menu Eksperimen.** Pada versi ini, menu web mengirim nama skenario `Terurut`, `Acak`, atau `Terbalik`, sementara fungsi pengukuran menerima `Ascending`, `Random`, atau `Descending`. Akibatnya, pengukuran dari menu tersebut gagal dan grafik hasilnya belum tersedia. Gunakan perintah pada langkah 1 untuk memperoleh tabel waktu.

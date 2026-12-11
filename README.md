# Finance Tracker · Perbandingan Bubble Sort

Proyek Tugas Besar Analisis Kompleksitas Algoritma (AKA) ini membandingkan **Bubble Sort iteratif dan rekursif** dengan studi kasus pengurutan nominal transaksi. Versi iteratif menggunakan perulangan untuk berpindah ke lintasan berikutnya, sedangkan versi rekursif menggunakan pemanggilan fungsi.

<img width="2880" height="2048" alt="image" src="https://github.com/user-attachments/assets/83d96844-4128-4a65-a6e1-212adaf4ba37" />

Aplikasi web berbasis Python dan NiceGUI menyediakan pencatatan transaksi serta visualisasi langkah pengurutan. Melalui terminal, pengguna dapat menguji kedua algoritma pada data terurut, acak, atau terbalik dengan ukuran **1–1000 elemen**. Hasilnya berupa tabel waktu dalam milidetik, menggunakan median dari lima pengukuran setelah satu kali pemanasan.

Kedua versi berhenti ketika satu lintasan selesai tanpa pertukaran. Karena itu, kompleksitas waktunya **Θ(n)** untuk data yang sudah terurut dan **Θ(n²)** pada kasus rata-rata dan terburuk.

Untuk menjalankan aplikasi web atau mencoba eksperimen terminal, ikuti [panduan menjalankan proyek](GUIDE.md).

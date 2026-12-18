# 🏭 Data Warehouse & BI – Usaha Percetakan

Proyek UAS **Business Intelligence dan Data Warehouse**. Sistem ini mengolah data operasional percetakan lewat proses ETL ke dalam Data Warehouse (Star Schema), lalu menampilkannya di dashboard Streamlit.

🌐 **Live Dashboard:** https://uasbidatawarehouse.streamlit.app

---

## 📌 Tujuan

- Mengintegrasikan data operasional percetakan ke Data Warehouse
- Membangun ETL dengan Python dan Pandas
- Merancang model dimensional (Star Schema)
- Menyajikan insight bisnis lewat dashboard

## 🎯 Fokus Analisis

Analisis berfokus pada **pekerjaan finishing** (lipat, jahit benang, lem, wrapping, potong, dll.). Pertanyaan bisnis utama:

- Jenis finishing apa yang paling banyak dikerjakan?
- Bagaimana tren nilai finishing dari waktu ke waktu?
- Siapa pelanggan dan produk dengan kontribusi terbesar?

> **Catatan:** nilai yang dipakai adalah nilai pekerjaan finishing berdasarkan tarif pada dataset, bukan omzet total atau laba bersih.

## 🗂️ Dataset (Januari–November 2026)

| Indikator | Jumlah |
|---|---:|
| Pelanggan | 181 |
| Produk | 20 |
| Jenis finishing | 29 |
| Transaksi | 789 |
| Detail transaksi | 1.347 |
| Total nilai finishing | Rp447.485.000 |

*Angka di atas adalah dataset historis sebelum transaksi pengujian aplikasi.*

## 🏗️ Arsitektur

```text
printing_ops  →  Extract → Transform → Load  →  printing_dw  →  Dashboard Streamlit
(operasional)    (Python / Pandas / SQLAlchemy)   (Data Warehouse)
```

- **`printing_ops`**: database operasional (pelanggan, produk, finishing, transaksi, detail, referensi tarif)
- **`printing_dw`**: Data Warehouse untuk analisis

## 🔄 Proses ETL

1. **Extract**: ambil data dari `printing_ops`
2. **Transform**: gabungkan tabel, hitung tarif finishing, validasi data
3. **Load**: masukkan ke staging, dimensi, dan fakta (menggunakan transaksi database)

**Hasil validasi:** 1.347 baris dan total Rp447.485.000 cocok antara hasil transformasi dan `fact_finishing`.

## ⭐ Star Schema

- **Fact:** `fact_finishing` (grain: satu item finishing per detail transaksi)
- **Dimensi:** `dim_waktu`, `dim_pelanggan`, `dim_produk`, `dim_finishing`
- **Staging:** `stg_finishing_raw`, `stg_finishing`
- **Referensi:** `ref_tarif_finishing`, `ref_faktor_qty`

Total 9 tabel (2 staging, 4 dimensi, 1 fakta, 2 referensi).

## 📊 Dashboard

- KPI: total nilai, jumlah pekerjaan, transaksi, pelanggan, produk
- Analisis jenis finishing, tren waktu, pelanggan, dan produk
- Tabel detail, filter, dan ekspor data
- Halaman input transaksi

## 🧰 Teknologi

Python · Pandas · SQL · SQLAlchemy · PyMySQL · TiDB Cloud · Streamlit · Jupyter Notebook · GitHub

## 📁 Struktur Repository

```text
├── app.py                      # Dashboard utama
├── pages/1_Input_Transaksi.py  # Halaman input transaksi
├── etl_pipeline.py             # Proses ETL
├── hitung_tarif.py             # Logika perhitungan tarif
├── db_connection.py            # Koneksi database
├── migrate_historical_data.py  # Migrasi data historis
├── ui_shared.py                # Komponen UI bersama
├── test_*.py / check_migration.py  # Pengujian dan validasi
├── 01_data_profiling.ipynb     # Profiling data
├── UAS_BI_*.sql                # Script SQL (DW, operasional, testing)
└── requirements.txt
```

## 🚀 Menjalankan Secara Lokal

```bash
git clone https://github.com/juanfellixs/UAS_BI_DataWarehouse.git
cd UAS_BI_DataWarehouse
pip install -r requirements.txt
```

Buat file `.env` (contoh format):

```env
DB_HOST=your_database_host
DB_PORT=4000
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_NAME=printing_ops
DB_SSL_CA=your_ca_certificate_path
```

Jalankan:

```bash
streamlit run app.py      # dashboard
python etl_pipeline.py    # ETL
```

> ⚠️ Jangan upload `.env`, password, atau Streamlit Secrets ke GitHub.

## ☁️ Deployment

Di-deploy lewat Streamlit Community Cloud dan terhubung ke TiDB Cloud. Kredensial dikelola lewat Streamlit Secrets.

## 🎓 Tujuan Akademik

Proyek ini dibuat untuk memenuhi UAS mata kuliah **Business Intelligence dan Data Warehouse**.

**Repository:** [UAS_BI_DataWarehouse](https://github.com/juanfellixs/UAS_BI_DataWarehouse)

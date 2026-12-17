-- Pengujian 1 : Jumlah baris seluruh tabel
USE printing_dw;

SELECT 'stg_finishing_raw' AS nama_tabel,
       COUNT(*) AS jumlah_baris
FROM stg_finishing_raw

UNION ALL

SELECT 'stg_finishing', COUNT(*)
FROM stg_finishing

UNION ALL

SELECT 'dim_waktu', COUNT(*)
FROM dim_waktu

UNION ALL

SELECT 'dim_pelanggan', COUNT(*)
FROM dim_pelanggan

UNION ALL

SELECT 'dim_produk', COUNT(*)
FROM dim_produk

UNION ALL

SELECT 'dim_finishing', COUNT(*)
FROM dim_finishing

UNION ALL

SELECT 'fact_finishing', COUNT(*)
FROM fact_finishing;


-- Pengujian 2 : Total nilai dan jumlah pekerjaan
SELECT
    COUNT(*) AS jumlah_baris_fakta,
    SUM(jumlah_rp) AS total_nilai_finishing,
    COUNT(DISTINCT tanggal_key) AS jumlah_tanggal,
    COUNT(DISTINCT pelanggan_key) AS jumlah_pelanggan,
    COUNT(DISTINCT produk_key) AS jumlah_produk,
    COUNT(DISTINCT finishing_key) AS jumlah_finishing
FROM fact_finishing;


-- Pengujian 3: Pemeriksaan relasi dan foreign key
SELECT
    COUNT(*) AS total_fakta,

    SUM(w.tanggal_key IS NULL) AS waktu_tidak_ditemukan,

    SUM(p.pelanggan_key IS NULL) AS pelanggan_tidak_ditemukan,

    SUM(pr.produk_key IS NULL) AS produk_tidak_ditemukan,

    SUM(f.finishing_key IS NULL) AS finishing_tidak_ditemukan

FROM fact_finishing ff

LEFT JOIN dim_waktu w
    ON ff.tanggal_key = w.tanggal_key

LEFT JOIN dim_pelanggan p
    ON ff.pelanggan_key = p.pelanggan_key

LEFT JOIN dim_produk pr
    ON ff.produk_key = pr.produk_key

LEFT JOIN dim_finishing f
    ON ff.finishing_key = f.finishing_key;


-- Pengujian 4: Pemeriksaan konsistensi nilai staging dan fakta
SELECT
    (SELECT COUNT(*) FROM stg_finishing) AS jumlah_staging,
    (SELECT COUNT(*) FROM fact_finishing) AS jumlah_fakta,
    (SELECT SUM(jumlah_rp) FROM stg_finishing) AS total_staging,
    (SELECT SUM(jumlah_rp) FROM fact_finishing) AS total_fakta;
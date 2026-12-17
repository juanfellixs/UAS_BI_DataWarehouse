-- MEMBUAT DATABASE OPERASIONAL
CREATE DATABASE IF NOT EXISTS printing_ops;

-- MEMBUAT DATABASE DATA WAREHOUSE
CREATE DATABASE IF NOT EXISTS printing_dw;

-- MELIHAT DATABASE YANG TERSEDIA
SHOW DATABASES;

-- MEMBUAT TABEL STAGING RAW
USE printing_dw;

-- Membuat tabel penampung data mentah finishing
CREATE TABLE IF NOT EXISTS stg_finishing_raw (
    tanggal VARCHAR(30),
    no_transaksi VARCHAR(20),
    pelanggan VARCHAR(100),
    produk VARCHAR(100),
    ukuran VARCHAR(30),
    halaman VARCHAR(20),
    jenis_finishing VARCHAR(30),
    detail_finishing VARCHAR(100),
    jumlah_unit VARCHAR(20),
    satuan_unit VARCHAR(30),
    banyaknya_pcs VARCHAR(20),
    tarif_per_unit VARCHAR(20),
    harga_satuan VARCHAR(20),
    biaya_minimum VARCHAR(20),
    jumlah_rp VARCHAR(20)
);

-- Memeriksa folder yang diizinkan MySQL untuk membaca file
SHOW VARIABLES LIKE 'secure_file_priv';

-- Mengimpor CSV Data Finishing ke tabel staging raw
USE printing_dw;
LOAD DATA INFILE
'C:/ProgramData/MySQL/MySQL Server 8.4/Uploads/Dataset_Percetakan_Jan-Nov - Data Finishing.csv'
INTO TABLE stg_finishing_raw
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\r\n'
IGNORE 1 ROWS;

-- Menghitung jumlah baris hasil import
SELECT COUNT(*) AS total_baris
FROM stg_finishing_raw;

-- Melihat 10 baris pertama dari staging raw
SELECT *
FROM stg_finishing_raw
LIMIT 10;

-- Memeriksa format nilai jumlah_unit
SELECT DISTINCT jumlah_unit
FROM stg_finishing_raw
ORDER BY jumlah_unit;

-- MEMBUAT TABEL STAGING TERSTRUKTUR 
USE printing_dw;

CREATE TABLE stg_finishing (
    tanggal VARCHAR(30),
    no_transaksi VARCHAR(20),
    pelanggan VARCHAR(100),
    produk VARCHAR(100),
    ukuran VARCHAR(30),
    halaman INT,
    jenis_finishing VARCHAR(30),
    detail_finishing VARCHAR(100),
    jumlah_unit DECIMAL(8,2),
    satuan_unit VARCHAR(30),
    banyaknya_pcs INT,
    tarif_per_unit DECIMAL(12,2),
    harga_satuan DECIMAL(12,2),
    biaya_minimum DECIMAL(14,2),
    jumlah_rp DECIMAL(14,2)
);

-- Transformasi data raw ke staging terstruktur
INSERT INTO stg_finishing (
    tanggal, no_transaksi, pelanggan, produk, ukuran, halaman,
    jenis_finishing, detail_finishing, jumlah_unit, satuan_unit,
    banyaknya_pcs, tarif_per_unit, harga_satuan, biaya_minimum, jumlah_rp
)
SELECT
    tanggal,
    no_transaksi,
    pelanggan,
    produk,
    ukuran,
    CAST(halaman AS UNSIGNED),                                  -- Mengubah halaman menjadi bilangan bulat
    jenis_finishing,
    detail_finishing,
    CAST(REPLACE(jumlah_unit, ',', '.') AS DECIMAL(8,2)),       -- Mengubah koma desimal menjadi titik
    satuan_unit,
    CAST(REPLACE(banyaknya_pcs, '.', '') AS UNSIGNED),          -- Menghapus pemisah ribuan
    CAST(REPLACE(tarif_per_unit, '.', '') AS DECIMAL(12,2)),
    CAST(REPLACE(harga_satuan, '.', '') AS DECIMAL(12,2)),
    CAST(REPLACE(biaya_minimum, '.', '') AS DECIMAL(14,2)),
    CAST(REPLACE(jumlah_rp, '.', '') AS DECIMAL(14,2))
FROM stg_finishing_raw;                                         -- Mengambil data dari tabel raw


-- Memeriksa kelengkapan data pada tabel staging (MISSING VALUE)
SELECT
    SUM(tanggal IS NULL OR tanggal = '') AS null_tanggal,
    SUM(no_transaksi IS NULL OR no_transaksi = '') AS null_transaksi,
    SUM(pelanggan IS NULL OR pelanggan = '') AS null_pelanggan,
    SUM(produk IS NULL OR produk = '') AS null_produk,
    SUM(jenis_finishing IS NULL OR jenis_finishing = '') AS null_jenis,
    SUM(banyaknya_pcs IS NULL) AS null_pcs,
    SUM(jumlah_rp IS NULL) AS null_jumlah
FROM stg_finishing;

-- Memeriksa kombinasi tanggal, transaksi, produk, dan detail finishing
SELECT
    tanggal,
    no_transaksi,
    produk,
    detail_finishing,
    COUNT(*) AS jumlah_kemunculan
FROM stg_finishing
GROUP BY
    tanggal,
    no_transaksi,
    produk,
    detail_finishing
HAVING COUNT(*) > 1;

-- Memeriksa duplikasi seluruh kolom
-- Menghitung kelompok baris yang identik sepenuhnya
SELECT COUNT(*) AS kelompok_duplikat_penuh
FROM (
    SELECT 1
    FROM stg_finishing
    GROUP BY
        tanggal, no_transaksi, pelanggan, produk, ukuran, halaman,
        jenis_finishing, detail_finishing, jumlah_unit, satuan_unit,
        banyaknya_pcs, tarif_per_unit, harga_satuan, biaya_minimum, jumlah_rp
    HAVING COUNT(*) > 1
) AS data_duplikat;

-- Menambahkan kolom tanggal bertipe DATE
-- Kolom asli tetap dipertahankan sebagai data sumber
ALTER TABLE stg_finishing
ADD COLUMN tanggal_dt DATE;

-- Mengubah format tanggal DD-MM-YYYY menjadi DATE
UPDATE stg_finishing
SET tanggal_dt = STR_TO_DATE(tanggal, '%d-%m-%Y');

-- Memeriksa hasil konversi tanggal
SELECT
    tanggal,
    tanggal_dt
FROM stg_finishing
LIMIT 10;

-- MEMBUAT 4 TABEL DIMENSI
-- A. Membuat tabel dimensi waktu
-- Menyimpan informasi tanggal, hari, bulan, kuartal, dan tahun
USE printing_dw;
CREATE TABLE dim_waktu (
    tanggal_key INT PRIMARY KEY,
    tanggal DATE NOT NULL,
    hari TINYINT,
    nama_hari VARCHAR(10),
    bulan TINYINT,
    nama_bulan VARCHAR(15),
    kuartal TINYINT,
    tahun SMALLINT
) ENGINE=InnoDB;

-- B. Membuat tabel dimensi pelanggan
-- Menyimpan identitas unik setiap pelanggan
CREATE TABLE dim_pelanggan (
    pelanggan_key INT AUTO_INCREMENT PRIMARY KEY,
    nama_pelanggan VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- C. Membuat tabel dimensi produk
-- Menyimpan nama produk, ukuran, dan jumlah halaman
CREATE TABLE dim_produk (
    produk_key INT AUTO_INCREMENT PRIMARY KEY,
    nama_produk VARCHAR(100) NOT NULL,
    ukuran VARCHAR(30),
    halaman INT,
    UNIQUE (nama_produk, ukuran, halaman)
) ENGINE=InnoDB;

-- D. Membuat tabel dimensi finishing
-- Menyimpan jenis, detail, dan satuan pekerjaan finishing
CREATE TABLE dim_finishing (
    finishing_key INT AUTO_INCREMENT PRIMARY KEY,
    jenis_finishing VARCHAR(30) NOT NULL,
    detail_finishing VARCHAR(100) NOT NULL,
    satuan_unit VARCHAR(30),
    UNIQUE (jenis_finishing, detail_finishing, satuan_unit)
) ENGINE=InnoDB;

-- PENGISIAN TABEL DIMENSI
-- A. Mengisi dimensi waktu
-- Mengambil tanggal unik dan membentuk atribut kalender
SET lc_time_names = 'id_ID';
INSERT INTO dim_waktu (
    tanggal_key,
    tanggal,
    hari,
    nama_hari,
    bulan,
    nama_bulan,
    kuartal,
    tahun
)
SELECT DISTINCT
    DATE_FORMAT(tanggal_dt, '%Y%m%d') + 0,
    tanggal_dt,
    DAY(tanggal_dt),
    DAYNAME(tanggal_dt),
    MONTH(tanggal_dt),
    MONTHNAME(tanggal_dt),
    QUARTER(tanggal_dt),
    YEAR(tanggal_dt)
FROM stg_finishing
WHERE tanggal_dt IS NOT NULL;

-- B. Mengisi dimensi pelanggan
-- Mengambil setiap nama pelanggan satu kali
INSERT INTO dim_pelanggan (nama_pelanggan)
SELECT DISTINCT pelanggan
FROM stg_finishing;

-- C. Mengisi dimensi produk
-- Mengambil kombinasi nama produk, ukuran, dan halaman yang unik
INSERT INTO dim_produk (nama_produk, ukuran, halaman)
SELECT DISTINCT
    produk,
    ukuran,
    halaman
FROM stg_finishing;

-- D. Mengisi dimensi finishing
-- Mengambil kombinasi jenis, detail, dan satuan finishing yang unik
INSERT INTO dim_finishing (
    jenis_finishing,
    detail_finishing,
    satuan_unit
)
SELECT DISTINCT
    jenis_finishing,
    detail_finishing,
    satuan_unit
FROM stg_finishing;

-- PEMBUATAN TABEL FAKTA
-- Menyimpan transaksi pekerjaan finishing dan foreign key ke tabel dimensi
CREATE TABLE fact_finishing (
    finishing_id INT AUTO_INCREMENT PRIMARY KEY,
    no_transaksi VARCHAR(20) NOT NULL,
    tanggal_key INT NOT NULL,
    pelanggan_key INT NOT NULL,
    produk_key INT NOT NULL,
    finishing_key INT NOT NULL,
    jumlah_unit DECIMAL(8,2),
    banyaknya_pcs INT,
    tarif_per_unit DECIMAL(12,2),
    harga_satuan DECIMAL(12,2),
    biaya_minimum DECIMAL(14,2),
    jumlah_rp DECIMAL(14,2),

    -- Relasi ke empat tabel dimensi
    FOREIGN KEY (tanggal_key)
        REFERENCES dim_waktu(tanggal_key),

    FOREIGN KEY (pelanggan_key)
        REFERENCES dim_pelanggan(pelanggan_key),

    FOREIGN KEY (produk_key)
        REFERENCES dim_produk(produk_key),

    FOREIGN KEY (finishing_key)
        REFERENCES dim_finishing(finishing_key)
) ENGINE=InnoDB;

-- PENGISIAN TABEL FAKTA
-- Menghubungkan data staging dengan surrogate key dari empat dimensi
INSERT INTO fact_finishing (
    no_transaksi,
    tanggal_key,
    pelanggan_key,
    produk_key,
    finishing_key,
    jumlah_unit,
    banyaknya_pcs,
    tarif_per_unit,
    harga_satuan,
    biaya_minimum,
    jumlah_rp
)
SELECT
    s.no_transaksi,
    DATE_FORMAT(s.tanggal_dt, '%Y%m%d') + 0,
    p.pelanggan_key,
    pr.produk_key,
    f.finishing_key,
    s.jumlah_unit,
    s.banyaknya_pcs,
    s.tarif_per_unit,
    s.harga_satuan,
    s.biaya_minimum,
    s.jumlah_rp
FROM stg_finishing s
JOIN dim_pelanggan p
    ON p.nama_pelanggan = s.pelanggan
JOIN dim_produk pr
    ON pr.nama_produk = s.produk
    AND pr.ukuran = s.ukuran
    AND pr.halaman = s.halaman
JOIN dim_finishing f
    ON f.jenis_finishing = s.jenis_finishing
    AND f.detail_finishing = s.detail_finishing
    AND f.satuan_unit = s.satuan_unit;

-- VALIDASI STAR SCHEMA
-- Memeriksa jumlah baris fakta dan jumlah data pada setiap dimensi
SELECT
    (SELECT COUNT(*) FROM fact_finishing) AS baris_fakta,
    (SELECT SUM(jumlah_rp) FROM fact_finishing) AS total_nilai_finishing,
    (SELECT COUNT(*) FROM dim_pelanggan) AS jumlah_pelanggan,
    (SELECT COUNT(*) FROM dim_produk) AS jumlah_produk,
    (SELECT COUNT(*) FROM dim_finishing) AS jumlah_dimensi_finishing,
    (SELECT COUNT(*) FROM dim_waktu) AS jumlah_dimensi_waktu;

-- PERBAIKAN DIMENSI WAKTU
-- Menyesuaikan nama bulan Februari agar sesuai ejaan bahasa Indonesia
UPDATE dim_waktu
SET nama_bulan = 'Februari'
WHERE bulan = 2;

-- OLAP

-- 1. ROLL-UP
-- Menampilkan pekerjaan dan nilai finishing per bulan, kuartal, dan keseluruhan
SELECT
    CASE
        WHEN w.kuartal IS NULL THEN 'TOTAL KESELURUHAN'
        WHEN w.bulan IS NULL THEN CONCAT('TOTAL KUARTAL ', w.kuartal)
        ELSE CONCAT('KUARTAL ', w.kuartal)
    END AS kelompok,

    w.bulan,

    CASE
        WHEN w.bulan IS NULL THEN '-'
        ELSE MAX(w.nama_bulan)
    END AS nama_bulan,

    COUNT(*) AS jumlah_pekerjaan,
    SUM(f.jumlah_rp) AS total_finishing

FROM fact_finishing f
JOIN dim_waktu w
    ON w.tanggal_key = f.tanggal_key

GROUP BY
    w.kuartal,
    w.bulan
WITH ROLLUP;


-- 2A. DRILL-DOWN TINGKAT 1
-- Menganalisis jumlah pekerjaan dan nilai finishing setiap jenis pekerjaan
-- Menghitung persentase kontribusi terhadap total nilai finishing
SELECT
    d.jenis_finishing,
    COUNT(*) AS jumlah_pekerjaan,
    SUM(f.jumlah_rp) AS total_finishing,
    ROUND(
        SUM(f.jumlah_rp) * 100 /
        (SELECT SUM(jumlah_rp) FROM fact_finishing),
        1
    ) AS persentase
FROM fact_finishing f
JOIN dim_finishing d
    ON d.finishing_key = f.finishing_key
GROUP BY d.jenis_finishing
ORDER BY total_finishing DESC;

-- 2B. DRILL-DOWN TINGKAT 2
-- Memperinci jumlah pekerjaan dan nilai finishing berdasarkan detail pekerjaan Lipat
SELECT
    d.detail_finishing,
    COUNT(*) AS jumlah_pekerjaan,
    SUM(f.jumlah_rp) AS total_finishing
FROM fact_finishing f
JOIN dim_finishing d
    ON d.finishing_key = f.finishing_key
WHERE d.jenis_finishing = 'Lipat'
GROUP BY d.detail_finishing
ORDER BY total_finishing DESC;

-- 3. SLICING
-- Memfilter satu jenis finishing, yaitu Lipat
-- Menganalisis nilai finishing Lipat berdasarkan bulan
SELECT
    w.bulan,
    w.nama_bulan,
    SUM(f.jumlah_rp) AS pendapatan_lipat
FROM fact_finishing f
JOIN dim_waktu w
    ON w.tanggal_key = f.tanggal_key
JOIN dim_finishing d
    ON d.finishing_key = f.finishing_key
WHERE d.jenis_finishing = 'Lipat'
GROUP BY
    w.bulan,
    w.nama_bulan
ORDER BY w.bulan;

-- 4. DICING
-- Memfilter dua dimensi sekaligus, yaitu jenis finishing dan kuartal
-- Menganalisis nilai pekerjaan pada kuartal 3 dan 4
SELECT
    d.jenis_finishing,
    w.kuartal,
    SUM(f.jumlah_rp) AS total_finishing
FROM fact_finishing f
JOIN dim_waktu w
    ON w.tanggal_key = f.tanggal_key
JOIN dim_finishing d
    ON d.finishing_key = f.finishing_key
WHERE d.jenis_finishing IN ('Lipat', 'Jahit Benang')
  AND w.kuartal IN (3, 4)
GROUP BY
    d.jenis_finishing,
    w.kuartal
ORDER BY
    d.jenis_finishing,
    w.kuartal;

-- 5. PIVOT
-- Membandingkan nilai setiap jenis finishing berdasarkan bulan
-- Setiap jenis finishing ditampilkan sebagai kolom tersendiri
SELECT
    w.bulan,
    w.nama_bulan,

    SUM(CASE WHEN d.jenis_finishing = 'Lipat'
        THEN f.jumlah_rp ELSE 0 END) AS lipat,

    SUM(CASE WHEN d.jenis_finishing = 'Potong'
        THEN f.jumlah_rp ELSE 0 END) AS potong,

    SUM(CASE WHEN d.jenis_finishing = 'Jahit Kawat'
        THEN f.jumlah_rp ELSE 0 END) AS jahit_kawat,

    SUM(CASE WHEN d.jenis_finishing = 'Bending'
        THEN f.jumlah_rp ELSE 0 END) AS bending,

    SUM(CASE WHEN d.jenis_finishing = 'Wrapping'
        THEN f.jumlah_rp ELSE 0 END) AS wrapping,

    SUM(CASE WHEN d.jenis_finishing = 'Jahit Benang'
        THEN f.jumlah_rp ELSE 0 END) AS jahit_benang,

    SUM(CASE WHEN d.jenis_finishing = 'Lem'
        THEN f.jumlah_rp ELSE 0 END) AS lem,

    SUM(f.jumlah_rp) AS total

FROM fact_finishing f
JOIN dim_waktu w
    ON w.tanggal_key = f.tanggal_key
JOIN dim_finishing d
    ON d.finishing_key = f.finishing_key

GROUP BY
    w.bulan,
    w.nama_bulan
ORDER BY w.bulan;

-- 6. Top 10 pelanggan berdasarkan pendapatan
SELECT p.nama_pelanggan,
       COUNT(DISTINCT f.no_transaksi) AS jumlah_transaksi,
       SUM(f.jumlah_rp) AS pendapatan
FROM fact_finishing f
JOIN dim_pelanggan p ON p.pelanggan_key = f.pelanggan_key
GROUP BY p.nama_pelanggan
ORDER BY pendapatan DESC
LIMIT 10;

-- 7. Top 10 produk berdasarkan pendapatan
SELECT
    pr.nama_produk,
    COUNT(*) AS jumlah_pekerjaan,
    SUM(f.jumlah_rp) AS pendapatan
FROM fact_finishing f
JOIN dim_produk pr
    ON pr.produk_key = f.produk_key
GROUP BY pr.nama_produk
ORDER BY pendapatan DESC
LIMIT 10;
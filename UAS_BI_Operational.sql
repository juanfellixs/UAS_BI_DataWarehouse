USE printing_ops;

-- 1. Tabel master pelanggan
CREATE TABLE pelanggan (
    pelanggan_id INT AUTO_INCREMENT PRIMARY KEY,
    nama_pelanggan VARCHAR(100) NOT NULL UNIQUE
);

-- 2. Tabel master produk
CREATE TABLE produk (
    produk_id INT AUTO_INCREMENT PRIMARY KEY,
    nama_produk VARCHAR(100) NOT NULL,
    ukuran VARCHAR(30),
    halaman INT,
    UNIQUE KEY uk_produk (nama_produk, ukuran, halaman)
);

-- 3. Tabel master finishing
CREATE TABLE finishing (
    finishing_id INT AUTO_INCREMENT PRIMARY KEY,
    jenis_finishing VARCHAR(30) NOT NULL,
    detail_finishing VARCHAR(100) NOT NULL,
    satuan_unit VARCHAR(30) NOT NULL,
    UNIQUE KEY uk_finishing (
        jenis_finishing,
        detail_finishing,
        satuan_unit
    )
);

-- 4. Tabel utama transaksi
CREATE TABLE transaksi (
    transaksi_id INT AUTO_INCREMENT PRIMARY KEY,
    no_transaksi VARCHAR(30) NOT NULL UNIQUE,
    tanggal DATE NOT NULL,
    pelanggan_id INT NOT NULL,
    CONSTRAINT fk_transaksi_pelanggan
        FOREIGN KEY (pelanggan_id)
        REFERENCES pelanggan(pelanggan_id)
);

-- 5. Tabel detail transaksi
CREATE TABLE transaksi_detail (
    detail_id INT AUTO_INCREMENT PRIMARY KEY,
    transaksi_id INT NOT NULL,
    produk_id INT NOT NULL,
    finishing_id INT NOT NULL,
    jumlah_unit DECIMAL(8,2),
    banyaknya_pcs INT NOT NULL,
    tarif_per_unit DECIMAL(12,2),
    harga_satuan DECIMAL(12,2),
    biaya_minimum DECIMAL(14,2),
    jumlah_rp DECIMAL(14,2) NOT NULL,

    CONSTRAINT fk_detail_transaksi
        FOREIGN KEY (transaksi_id)
        REFERENCES transaksi(transaksi_id),

    CONSTRAINT fk_detail_produk
        FOREIGN KEY (produk_id)
        REFERENCES produk(produk_id),

    CONSTRAINT fk_detail_finishing
        FOREIGN KEY (finishing_id)
        REFERENCES finishing(finishing_id)
);

-- 6. Identitas baris sumber historis
ALTER TABLE transaksi_detail
ADD COLUMN source_row_no INT NULL UNIQUE;

-- Verifikasi
SHOW TABLES FROM printing_ops;
DESCRIBE printing_ops.transaksi_detail;

-- Validasi Struktur
DESCRIBE transaksi;
DESCRIBE transaksi_detail;

SELECT
    TABLE_NAME,
    COLUMN_NAME,
    CONSTRAINT_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'printing_ops'
  AND REFERENCED_TABLE_NAME IS NOT NULL;

-- Koreksi desain tabel transaksi 
-- Koreksi unique key transaksi
ALTER TABLE transaksi
DROP INDEX no_transaksi;

ALTER TABLE transaksi
ADD CONSTRAINT uk_tanggal_no_transaksi
UNIQUE (tanggal, no_transaksi);

SHOW INDEX FROM printing_ops.transaksi;


-- validasi database operasional
USE printing_ops;

-- 1. Validasi jumlah data setiap tabel
SELECT 'pelanggan' AS nama_tabel, COUNT(*) AS jumlah
FROM pelanggan
UNION ALL
SELECT 'produk', COUNT(*) FROM produk
UNION ALL
SELECT 'finishing', COUNT(*) FROM finishing
UNION ALL
SELECT 'transaksi', COUNT(*) FROM transaksi
UNION ALL
SELECT 'transaksi_detail', COUNT(*) FROM transaksi_detail;

-- 2. Validasi total nilai pekerjaan
SELECT
    COUNT(*) AS jumlah_detail,
    SUM(jumlah_rp) AS total_nilai_finishing
FROM transaksi_detail;

-- 3. Validasi detail tanpa relasi transaksi
SELECT COUNT(*) AS detail_tanpa_transaksi
FROM transaksi_detail td
LEFT JOIN transaksi t
    ON td.transaksi_id = t.transaksi_id
WHERE t.transaksi_id IS NULL;

-- 4. Validasi detail tanpa relasi produk
SELECT COUNT(*) AS detail_tanpa_produk
FROM transaksi_detail td
LEFT JOIN produk p
    ON td.produk_id = p.produk_id
WHERE p.produk_id IS NULL;

-- 5. Validasi detail tanpa relasi finishing
SELECT COUNT(*) AS detail_tanpa_finishing
FROM transaksi_detail td
LEFT JOIN finishing f
    ON td.finishing_id = f.finishing_id
WHERE f.finishing_id IS NULL;


-- sebelum load: periksa kondsi data warehouse
USE printing_dw;

-- 1. Periksa jumlah data staging
SELECT 'stg_finishing_raw' AS nama_tabel, COUNT(*) AS jumlah
FROM stg_finishing_raw
UNION ALL
SELECT 'stg_finishing', COUNT(*)
FROM stg_finishing;

-- 2. Periksa jumlah data dimensi
SELECT 'dim_waktu' AS nama_tabel, COUNT(*) AS jumlah
FROM dim_waktu
UNION ALL
SELECT 'dim_pelanggan', COUNT(*)
FROM dim_pelanggan
UNION ALL
SELECT 'dim_produk', COUNT(*)
FROM dim_produk
UNION ALL
SELECT 'dim_finishing', COUNT(*)
FROM dim_finishing;

-- 3. Periksa jumlah data fakta
SELECT COUNT(*) AS jumlah_fakta,
       SUM(jumlah_rp) AS total_nilai_finishing
FROM fact_finishing;

-- periksa struktur tabel tujuan
USE printing_dw;

-- 1. Struktur staging
DESCRIBE stg_finishing_raw;
DESCRIBE stg_finishing;

-- 2. Struktur dimensi
DESCRIBE dim_waktu;
DESCRIBE dim_pelanggan;
DESCRIBE dim_produk;
DESCRIBE dim_finishing;

-- 3. Struktur fakta
DESCRIBE fact_finishing;


-- verifikasi tambahan
USE printing_dw;

SELECT
    TABLE_NAME,
    COLUMN_NAME,
    CONSTRAINT_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'printing_dw'
  AND TABLE_NAME = 'fact_finishing'
  AND REFERENCED_TABLE_NAME IS NOT NULL;


SELECT
    TABLE_NAME,
    ENGINE
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'printing_dw'
  AND TABLE_NAME IN (
      'stg_finishing_raw',
      'stg_finishing',
      'dim_waktu',
      'dim_pelanggan',
      'dim_produk',
      'dim_finishing',
      'fact_finishing'
  );
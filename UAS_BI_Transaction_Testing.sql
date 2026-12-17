USE printing_ops;
SHOW TABLES;

DESCRIBE finishing;
DESCRIBE transaksi_detail;

-- Cek variasi jenis_finishing pada data
SELECT
    jenis_finishing,
    COUNT(*) AS jumlah_detail
FROM finishing
GROUP BY jenis_finishing
ORDER BY jenis_finishing;

USE printing_ops;

SELECT
    jenis_finishing,
    detail_finishing,
    satuan_unit
FROM finishing
ORDER BY
    jenis_finishing,
    finishing_id;

USE printing_ops;

SELECT
    jenis_finishing,
    detail_finishing,
    satuan_unit
FROM finishing
ORDER BY jenis_finishing, detail_finishing;




USE printing_ops;

-- Tabel referensi tarif dasar dan biaya minimum finishing
CREATE TABLE IF NOT EXISTS ref_tarif_finishing (
    tarif_id INT AUTO_INCREMENT PRIMARY KEY,
    jenis_finishing VARCHAR(30) NOT NULL UNIQUE,
    tarif_dasar DECIMAL(12,2) NOT NULL,
    biaya_minimum DECIMAL(14,2) NOT NULL,
    status_tarif VARCHAR(20) NOT NULL DEFAULT 'ESTIMASI',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabel referensi faktor berdasarkan jumlah cetak
CREATE TABLE IF NOT EXISTS ref_faktor_qty (
    faktor_id INT AUTO_INCREMENT PRIMARY KEY,
    qty_min INT NOT NULL,
    qty_max INT NULL,
    faktor DECIMAL(5,2) NOT NULL,
    UNIQUE KEY uq_rentang_qty (qty_min),
    CHECK (qty_min >= 0),
    CHECK (qty_max IS NULL OR qty_max >= qty_min)
);



-- Mengisi tarif dasar dan biaya minimum setiap finishing
INSERT INTO ref_tarif_finishing
(jenis_finishing, tarif_dasar, biaya_minimum, status_tarif)
VALUES
('Lipat', 70, 150000, 'ESTIMASI'),
('Bending', 50, 100000, 'ESTIMASI'),
('Jahit Kawat', 90, 150000, 'ESTIMASI'),
('Jahit Benang', 200, 250000, 'ESTIMASI'),
('Lem', 1200, 250000, 'ESTIMASI'),
('Potong', 40, 75000, 'ESTIMASI'),
('Wrapping', 250, 100000, 'ESTIMASI');

-- Mengisi faktor berdasarkan rentang jumlah cetak
INSERT INTO ref_faktor_qty
(qty_min, qty_max, faktor)
VALUES
(0, 200, 1.50),
(201, 500, 1.25),
(501, 1000, 1.10),
(1001, 3500, 1.00),
(3501, 5000, 0.90),
(5001, NULL, 0.80);

-- Validasi keberhasilan input
SELECT * FROM ref_tarif_finishing;
SELECT * FROM ref_faktor_qty ORDER BY qty_min;

-- Validasi hubungan referensi
USE printing_ops;

SELECT
    f.jenis_finishing,
    r.tarif_dasar,
    r.biaya_minimum,
    r.status_tarif
FROM (
    SELECT DISTINCT jenis_finishing
    FROM finishing
) f
LEFT JOIN ref_tarif_finishing r
    ON f.jenis_finishing = r.jenis_finishing
ORDER BY f.jenis_finishing;

SELECT
    qty_min,
    qty_max,
    faktor
FROM ref_faktor_qty
ORDER BY qty_min;


USE printing_ops;
DESCRIBE transaksi;
DESCRIBE produk;


USE printing_ops;

-- Memeriksa struktur pelanggan
DESCRIBE pelanggan;

-- Memeriksa aturan unik nomor transaksi
SHOW INDEX FROM transaksi;

-- Contoh data produk
SELECT * FROM produk LIMIT 5;

-- Contoh data pelanggan
SELECT * FROM pelanggan LIMIT 5;


SELECT
    no_transaksi,
    tanggal
FROM printing_ops.transaksi
ORDER BY tanggal DESC, no_transaksi
LIMIT 5;

SHOW CREATE TABLE printing_ops.transaksi;
SHOW CREATE TABLE printing_ops.transaksi_detail;
SHOW CREATE TABLE printing_ops.pelanggan;

SELECT
    t.transaksi_id,
    t.no_transaksi,
    t.tanggal,
    p.nama_pelanggan
FROM printing_ops.transaksi t
JOIN printing_ops.pelanggan p
    ON t.pelanggan_id = p.pelanggan_id
WHERE t.transaksi_id = 790;

SELECT
    td.detail_id,
    t.no_transaksi,
    pr.nama_produk,
    f.jenis_finishing,
    f.detail_finishing,
    td.jumlah_unit,
    td.banyaknya_pcs,
    td.tarif_per_unit,
    td.harga_satuan,
    td.biaya_minimum,
    td.jumlah_rp
FROM printing_ops.transaksi_detail td
JOIN printing_ops.transaksi t
    ON td.transaksi_id = t.transaksi_id
JOIN printing_ops.produk pr
    ON td.produk_id = pr.produk_id
JOIN printing_ops.finishing f
    ON td.finishing_id = f.finishing_id
WHERE t.transaksi_id = 790;

SELECT
    t.no_transaksi,
    COUNT(td.detail_id) AS jumlah_detail,
    SUM(td.jumlah_rp) AS total_transaksi
FROM printing_ops.transaksi t
JOIN printing_ops.transaksi_detail td
    ON t.transaksi_id = td.transaksi_id
WHERE t.transaksi_id = 790
GROUP BY t.no_transaksi;




SELECT
    t.transaksi_id,
    t.no_transaksi,
    t.tanggal,
    p.nama_pelanggan,
    td.detail_id,
    pr.nama_produk,
    f.jenis_finishing,
    f.detail_finishing,
    td.jumlah_unit,
    td.banyaknya_pcs,
    td.jumlah_rp
FROM printing_ops.transaksi t
JOIN printing_ops.pelanggan p
    ON t.pelanggan_id = p.pelanggan_id
JOIN printing_ops.transaksi_detail td
    ON t.transaksi_id = td.transaksi_id
JOIN printing_ops.produk pr
    ON td.produk_id = pr.produk_id
JOIN printing_ops.finishing f
    ON td.finishing_id = f.finishing_id
WHERE t.transaksi_id = 791
ORDER BY td.detail_id;


SELECT
    t.transaksi_id,
    t.no_transaksi,
    COUNT(td.detail_id) AS jumlah_detail,
    SUM(td.jumlah_rp) AS total_transaksi
FROM printing_ops.transaksi t
JOIN printing_ops.transaksi_detail td
    ON t.transaksi_id = td.transaksi_id
WHERE t.transaksi_id = 791
GROUP BY t.transaksi_id, t.no_transaksi;





SELECT *
FROM printing_ops.pelanggan
WHERE nama_pelanggan = 'Uji Pelanggan Baru';

SELECT
    t.transaksi_id,
    t.no_transaksi,
    t.tanggal,
    p.pelanggan_id,
    p.nama_pelanggan
FROM printing_ops.transaksi t
JOIN printing_ops.pelanggan p
    ON t.pelanggan_id = p.pelanggan_id
WHERE t.transaksi_id = 792;

SELECT
    td.detail_id,
    pr.nama_produk,
    f.jenis_finishing,
    f.detail_finishing,
    td.jumlah_unit,
    td.banyaknya_pcs,
    td.jumlah_rp
FROM printing_ops.transaksi_detail td
JOIN printing_ops.produk pr
    ON td.produk_id = pr.produk_id
JOIN printing_ops.finishing f
    ON td.finishing_id = f.finishing_id
WHERE td.transaksi_id = 792;



SELECT
    t.transaksi_id,
    t.no_transaksi,
    t.pelanggan_id,
    p.nama_pelanggan
FROM printing_ops.transaksi t
JOIN printing_ops.pelanggan p
    ON t.pelanggan_id = p.pelanggan_id
WHERE t.no_transaksi = 'UJI-DUPLIKAT-PELANGGAN-001'
  AND t.tanggal = '2026-12-15';


SELECT
    COUNT(*) AS jumlah_pelanggan
FROM printing_ops.pelanggan
WHERE nama_pelanggan = 'Uji Pelanggan Baru';


-- Verifikasi ROLLBACK
-- Cek transaksi utama
SELECT *
FROM printing_ops.transaksi
WHERE no_transaksi = 'UJI-ROLLBACK-001'
  AND tanggal = '2026-12-15';

-- cek detail pekerjaan
SELECT td.*
FROM printing_ops.transaksi_detail td
JOIN printing_ops.transaksi t
    ON td.transaksi_id = t.transaksi_id
WHERE t.no_transaksi = 'UJI-ROLLBACK-001'
  AND t.tanggal = '2026-12-15';



SELECT
    t.transaksi_id,
    t.no_transaksi,
    COUNT(td.detail_id) AS jumlah_detail,
    SUM(td.jumlah_rp) AS total_transaksi
FROM printing_ops.transaksi t
JOIN printing_ops.transaksi_detail td
    ON t.transaksi_id = td.transaksi_id
WHERE t.transaksi_id = 795
GROUP BY t.transaksi_id, t.no_transaksi;



-- Sebelum menjalankan ETL, kita ambil kondisi awal database
-- kondisi database operasional 
SELECT
    COUNT(*) AS jumlah_detail,
    SUM(jumlah_rp) AS total_nilai
FROM printing_ops.transaksi_detail;

-- kondisi data warehouse
SELECT
    COUNT(*) AS jumlah_fakta,
    SUM(jumlah_rp) AS total_nilai
FROM printing_dw.fact_finishing;

-- kondisi staging
SELECT
    (SELECT COUNT(*) FROM printing_dw.stg_finishing_raw)
        AS jumlah_raw,
    (SELECT COUNT(*) FROM printing_dw.stg_finishing)
        AS jumlah_staging;


SELECT
    t.transaksi_id,
    t.no_transaksi,
    COUNT(td.detail_id) AS jumlah_detail,
    SUM(td.jumlah_rp) AS total_transaksi
FROM printing_ops.transaksi t
JOIN printing_ops.transaksi_detail td
    ON t.transaksi_id = td.transaksi_id
WHERE t.transaksi_id BETWEEN 790 AND 795
GROUP BY
    t.transaksi_id,
    t.no_transaksi
ORDER BY t.transaksi_id;

SELECT
    COUNT(*) AS jumlah_detail_pengujian,
    SUM(td.jumlah_rp) AS total_pengujian
FROM printing_ops.transaksi_detail td
JOIN printing_ops.transaksi t
    ON td.transaksi_id = t.transaksi_id
WHERE t.transaksi_id BETWEEN 790 AND 795;



SELECT
    COUNT(*) AS total_detail,
    SUM(source_row_no IS NULL) AS source_row_no_null,
    SUM(jumlah_unit IS NULL) AS jumlah_unit_null,
    SUM(tarif_per_unit IS NULL) AS tarif_per_unit_null,
    SUM(harga_satuan IS NULL) AS harga_satuan_null,
    SUM(biaya_minimum IS NULL) AS biaya_minimum_null,
    SUM(jumlah_rp IS NULL) AS jumlah_rp_null
FROM printing_ops.transaksi_detail;

SELECT
    t.no_transaksi,
    COUNT(*) AS jumlah_detail,
    SUM(td.source_row_no IS NULL) AS source_row_no_null
FROM printing_ops.transaksi_detail td
JOIN printing_ops.transaksi t
    ON td.transaksi_id = t.transaksi_id
GROUP BY t.no_transaksi
HAVING source_row_no_null > 0;

SELECT transaksi_id, no_transaksi, CHAR_LENGTH(no_transaksi) AS panjang
FROM printing_ops.transaksi
WHERE CHAR_LENGTH(no_transaksi) > 20;

USE printing_dw;

ALTER TABLE stg_finishing_raw
MODIFY COLUMN no_transaksi VARCHAR(30);

ALTER TABLE stg_finishing
MODIFY COLUMN no_transaksi VARCHAR(30);

ALTER TABLE fact_finishing
MODIFY COLUMN no_transaksi VARCHAR(30) NOT NULL;


SELECT
    TABLE_NAME,
    COLUMN_NAME,
    COLUMN_TYPE,
    IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'printing_dw'
  AND COLUMN_NAME = 'no_transaksi'
  AND TABLE_NAME IN (
      'stg_finishing_raw',
      'stg_finishing',
      'fact_finishing'
  );



USE printing_ops;

SELECT
    t.transaksi_id,
    t.no_transaksi,
    t.tanggal,
    p.nama_pelanggan,
    COUNT(td.detail_id) AS jumlah_detail,
    SUM(td.jumlah_rp) AS total_nilai
FROM transaksi t
JOIN pelanggan p
    ON p.pelanggan_id = t.pelanggan_id
LEFT JOIN transaksi_detail td
    ON td.transaksi_id = t.transaksi_id
WHERE t.no_transaksi LIKE 'UJI-%'
GROUP BY
    t.transaksi_id,
    t.no_transaksi,
    t.tanggal,
    p.nama_pelanggan
ORDER BY t.no_transaksi;


SELECT
    p.pelanggan_id,
    p.nama_pelanggan,
    COUNT(t.transaksi_id) AS jumlah_transaksi
FROM pelanggan p
LEFT JOIN transaksi t
    ON t.pelanggan_id = p.pelanggan_id
WHERE p.nama_pelanggan = 'Uji Pelanggan Baru'
GROUP BY p.pelanggan_id, p.nama_pelanggan;





-- Hapus data pengujian
USE printing_ops;

START TRANSACTION;

-- 1. Hapus detail dari 5 transaksi pengujian
DELETE td
FROM transaksi_detail td
JOIN transaksi t
    ON t.transaksi_id = td.transaksi_id
WHERE t.no_transaksi LIKE 'UJI-%';

-- 2. Hapus transaksi pengujian
DELETE FROM transaksi
WHERE no_transaksi LIKE 'UJI-%';

-- 3. Hapus pelanggan pengujian
DELETE FROM pelanggan
WHERE pelanggan_id = 182
  AND nama_pelanggan = 'Uji Pelanggan Baru';

-- Periksa hasil sebelum COMMIT
SELECT
    (SELECT COUNT(*)
     FROM transaksi
     WHERE no_transaksi LIKE 'UJI-%') AS transaksi_uji_tersisa,

    (SELECT COUNT(*)
     FROM transaksi_detail td
     JOIN transaksi t
       ON t.transaksi_id = td.transaksi_id
     WHERE t.no_transaksi LIKE 'UJI-%') AS detail_uji_tersisa,

    (SELECT COUNT(*)
     FROM pelanggan
     WHERE pelanggan_id = 182) AS pelanggan_uji_tersisa;

COMMIT;
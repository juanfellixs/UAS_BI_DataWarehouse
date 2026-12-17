DROP DATABASE IF EXISTS dw\_percetakan;  
CREATE DATABASE dw\_percetakan;  
USE dw\_percetakan;

CREATE TABLE stg\_finishing\_raw (  
  tanggal VARCHAR(30), no\_transaksi VARCHAR(20), pelanggan VARCHAR(100),  
  produk VARCHAR(100), ukuran VARCHAR(30), halaman VARCHAR(20),  
  jenis\_finishing VARCHAR(30), detail\_finishing VARCHAR(100),  
  jumlah\_unit VARCHAR(20), satuan\_unit VARCHAR(30), banyaknya\_pcs VARCHAR(20),  
  tarif\_per\_unit VARCHAR(20), harga\_satuan VARCHAR(20),  
  biaya\_minimum VARCHAR(20), jumlah\_rp VARCHAR(20)  
);

SELECT COUNT(\*) FROM stg\_finishing\_raw;   \-- harus 1347  
SELECT no\_transaksi, banyaknya\_pcs, tarif\_per\_unit, harga\_satuan, biaya\_minimum, jumlah\_rp  
FROM stg\_finishing\_raw LIMIT 5;  
SELECT DISTINCT jumlah\_unit FROM stg\_finishing\_raw;

CREATE TABLE stg\_finishing (  
  tanggal VARCHAR(30), no\_transaksi VARCHAR(20), pelanggan VARCHAR(100),  
  produk VARCHAR(100), ukuran VARCHAR(30), halaman INT,  
  jenis\_finishing VARCHAR(30), detail\_finishing VARCHAR(100),  
  jumlah\_unit DECIMAL(8,2), satuan\_unit VARCHAR(30), banyaknya\_pcs INT,  
  tarif\_per\_unit DECIMAL(12,2), harga\_satuan DECIMAL(12,2),  
  biaya\_minimum DECIMAL(14,2), jumlah\_rp DECIMAL(14,2)  
);

INSERT INTO stg\_finishing  
SELECT  
  tanggal, no\_transaksi, pelanggan, produk, ukuran,  
  CAST(halaman AS DECIMAL(10,2)),  
  jenis\_finishing, detail\_finishing,  
  CAST(jumlah\_unit AS DECIMAL(8,2)),  
  satuan\_unit,  
  CAST(REPLACE(REPLACE(banyaknya\_pcs,'.',''),',','') AS DECIMAL(12,2)),  
  CAST(REPLACE(REPLACE(tarif\_per\_unit,'.',''),',','') AS DECIMAL(12,2)),  
  CAST(REPLACE(REPLACE(harga\_satuan,'.',''),',','') AS DECIMAL(12,2)),  
  CAST(REPLACE(REPLACE(biaya\_minimum,'.',''),',','') AS DECIMAL(14,2)),  
  CAST(REPLACE(REPLACE(jumlah\_rp,'.',''),',','') AS DECIMAL(14,2))  
FROM stg\_finishing\_raw;

SELECT COUNT(\*) AS baris, SUM(jumlah\_rp) AS total\_rp FROM stg\_finishing;

USE dw\_percetakan;

\-- 1\. Nilai kosong (harus 0 semua)  
SELECT  
  SUM(tanggal IS NULL OR tanggal \= '')       AS null\_tanggal,  
  SUM(no\_transaksi IS NULL OR no\_transaksi \= '') AS null\_no\_transaksi,  
  SUM(pelanggan IS NULL OR pelanggan \= '')   AS null\_pelanggan,  
  SUM(produk IS NULL OR produk \= '')         AS null\_produk,  
  SUM(jenis\_finishing IS NULL OR jenis\_finishing \= '') AS null\_jenis,  
  SUM(banyaknya\_pcs IS NULL)                 AS null\_pcs,  
  SUM(jumlah\_rp IS NULL)                     AS null\_jumlah  
FROM stg\_finishing;

\-- 2\. Baris duplikat (harus kosong)  
SELECT tanggal, no\_transaksi, produk, detail\_finishing, COUNT(\*) AS n  
FROM stg\_finishing  
GROUP BY tanggal, no\_transaksi, produk, detail\_finishing  
HAVING COUNT(\*) \> 1;

\-- 3\. Nama pelanggan tidak konsisten (dua angka harus sama)  
SELECT COUNT(DISTINCT pelanggan)               AS asli,  
       COUNT(DISTINCT LOWER(TRIM(pelanggan)))  AS setelah\_dirapikan  
FROM stg\_finishing;

\-- 4\. Cek rumus biaya (harus 0\)  
SELECT COUNT(\*) AS baris\_tidak\_cocok  
FROM stg\_finishing  
WHERE ROUND(jumlah\_rp) \<\> ROUND(GREATEST(harga\_satuan \* banyaknya\_pcs, biaya\_minimum));

\-- 5\. Format tanggal  
SELECT tanggal FROM stg\_finishing LIMIT 5;

\-- Duplikat sepenuhnya (harus 0 kelompok)  
SELECT COUNT(\*) AS kelompok\_duplikat\_penuh  
FROM (  
  SELECT 1 FROM stg\_finishing  
  GROUP BY tanggal, no\_transaksi, pelanggan, produk, ukuran, halaman,  
           jenis\_finishing, detail\_finishing, jumlah\_unit, satuan\_unit,  
           banyaknya\_pcs, tarif\_per\_unit, harga\_satuan, biaya\_minimum, jumlah\_rp  
  HAVING COUNT(\*) \> 1  
) x;

\-- Lihat 6 baris dari 3 kelompok tadi  
SELECT s.\*  
FROM stg\_finishing s  
JOIN (  
  SELECT tanggal, no\_transaksi, produk, detail\_finishing  
  FROM stg\_finishing  
  GROUP BY tanggal, no\_transaksi, produk, detail\_finishing  
  HAVING COUNT(\*) \> 1  
) d USING (tanggal, no\_transaksi, produk, detail\_finishing)  
ORDER BY s.no\_transaksi, s.produk, s.detail\_finishing;

SET SQL\_SAFE\_UPDATES \= 0;  
\-- Tambah kolom tanggal bertipe DATE  
ALTER TABLE stg\_finishing ADD COLUMN tanggal\_dt DATE;

\-- Format sumber dd-mm-yyyy  
UPDATE stg\_finishing SET tanggal\_dt \= STR\_TO\_DATE(tanggal, '%d-%m-%Y');

\-- Cek: tidak boleh ada yang gagal (harus 0\)  
SELECT COUNT(\*) AS gagal\_konversi FROM stg\_finishing WHERE tanggal\_dt IS NULL;

\-- Cek rentang (harus 2026-01-01 sampai 2026-11-30)  
SELECT MIN(tanggal\_dt), MAX(tanggal\_dt) FROM stg\_finishing;

ITU BAGIAN 1  
USE dw\_percetakan;

\-- Dimensi waktu (kunci format yyyymmdd)  
CREATE TABLE dim\_waktu (  
  tanggal\_key INT PRIMARY KEY,  
  tanggal     DATE NOT NULL,  
  hari        TINYINT,  
  nama\_hari   VARCHAR(10),  
  bulan       TINYINT,  
  nama\_bulan  VARCHAR(15),  
  kuartal     TINYINT,  
  tahun       SMALLINT  
) ENGINE=InnoDB;

\-- Dimensi pelanggan  
CREATE TABLE dim\_pelanggan (  
  pelanggan\_key  INT AUTO\_INCREMENT PRIMARY KEY,  
  nama\_pelanggan VARCHAR(100) NOT NULL UNIQUE  
) ENGINE=InnoDB;

\-- Dimensi produk  
CREATE TABLE dim\_produk (  
  produk\_key  INT AUTO\_INCREMENT PRIMARY KEY,  
  nama\_produk VARCHAR(100) NOT NULL,  
  ukuran      VARCHAR(30),  
  halaman     INT,  
  UNIQUE (nama\_produk, ukuran, halaman)  
) ENGINE=InnoDB;

\-- Dimensi finishing  
CREATE TABLE dim\_finishing (  
  finishing\_key    INT AUTO\_INCREMENT PRIMARY KEY,  
  jenis\_finishing  VARCHAR(30) NOT NULL,  
  detail\_finishing VARCHAR(100) NOT NULL,  
  satuan\_unit      VARCHAR(30),  
  UNIQUE (jenis\_finishing, detail\_finishing, satuan\_unit)  
) ENGINE=InnoDB;

\-- Tabel fakta  
CREATE TABLE fact\_finishing (  
  finishing\_id   INT AUTO\_INCREMENT PRIMARY KEY,  
  no\_transaksi   VARCHAR(20) NOT NULL,  
  tanggal\_key    INT NOT NULL,  
  pelanggan\_key  INT NOT NULL,  
  produk\_key     INT NOT NULL,  
  finishing\_key  INT NOT NULL,  
  jumlah\_unit    DECIMAL(8,2),  
  banyaknya\_pcs  INT,  
  tarif\_per\_unit DECIMAL(12,2),  
  harga\_satuan   DECIMAL(12,2),  
  biaya\_minimum  DECIMAL(14,2),  
  jumlah\_rp      DECIMAL(14,2),  
  FOREIGN KEY (tanggal\_key)   REFERENCES dim\_waktu(tanggal\_key),  
  FOREIGN KEY (pelanggan\_key) REFERENCES dim\_pelanggan(pelanggan\_key),  
  FOREIGN KEY (produk\_key)    REFERENCES dim\_produk(produk\_key),  
  FOREIGN KEY (finishing\_key) REFERENCES dim\_finishing(finishing\_key)  
) ENGINE=InnoDB;

\-- Nama hari dan bulan dalam bahasa Indonesia  
SET lc\_time\_names \= 'id\_ID';

INSERT INTO dim\_waktu  
SELECT DISTINCT  
  DATE\_FORMAT(tanggal\_dt,'%Y%m%d') \+ 0,  
  tanggal\_dt,  
  DAY(tanggal\_dt),  
  DAYNAME(tanggal\_dt),  
  MONTH(tanggal\_dt),  
  MONTHNAME(tanggal\_dt),  
  QUARTER(tanggal\_dt),  
  YEAR(tanggal\_dt)  
FROM stg\_finishing;

INSERT INTO dim\_pelanggan (nama\_pelanggan)  
SELECT DISTINCT pelanggan FROM stg\_finishing;

INSERT INTO dim\_produk (nama\_produk, ukuran, halaman)  
SELECT DISTINCT produk, ukuran, halaman FROM stg\_finishing;

INSERT INTO dim\_finishing (jenis\_finishing, detail\_finishing, satuan\_unit)  
SELECT DISTINCT jenis\_finishing, detail\_finishing, satuan\_unit FROM stg\_finishing;

\-- Tabel fakta: hubungkan staging ke 4 dimensi  
INSERT INTO fact\_finishing  
  (no\_transaksi, tanggal\_key, pelanggan\_key, produk\_key, finishing\_key,  
   jumlah\_unit, banyaknya\_pcs, tarif\_per\_unit, harga\_satuan, biaya\_minimum, jumlah\_rp)  
SELECT  
  s.no\_transaksi,  
  DATE\_FORMAT(s.tanggal\_dt,'%Y%m%d') \+ 0,  
  p.pelanggan\_key,  
  pr.produk\_key,  
  f.finishing\_key,  
  s.jumlah\_unit, s.banyaknya\_pcs, s.tarif\_per\_unit,  
  s.harga\_satuan, s.biaya\_minimum, s.jumlah\_rp  
FROM stg\_finishing s  
JOIN dim\_pelanggan p ON p.nama\_pelanggan \= s.pelanggan  
JOIN dim\_produk pr   ON pr.nama\_produk \= s.produk  
                    AND pr.ukuran \= s.ukuran  
                    AND pr.halaman \= s.halaman  
JOIN dim\_finishing f ON f.jenis\_finishing \= s.jenis\_finishing  
                    AND f.detail\_finishing \= s.detail\_finishing  
                    AND f.satuan\_unit \= s.satuan\_unit;

SELECT  
  (SELECT COUNT(\*)       FROM fact\_finishing) AS baris\_fakta,     \-- harus 1347  
  (SELECT SUM(jumlah\_rp) FROM fact\_finishing) AS total\_rp,        \-- harus 447485000  
  (SELECT COUNT(\*) FROM dim\_pelanggan)        AS dim\_pelanggan,   \-- harus 181  
  (SELECT COUNT(\*) FROM dim\_produk)           AS dim\_produk,      \-- harus 20  
  (SELECT COUNT(\*) FROM dim\_finishing)        AS dim\_finishing,  
  (SELECT COUNT(\*) FROM dim\_waktu)            AS dim\_waktu;

USE dw\_percetakan;

\-- 1\. ROLL-UP: pendapatan per bulan, subtotal per kuartal, total keseluruhan  
\-- Baris dengan NULL \= baris subtotal  
SELECT w.kuartal, w.bulan, w.nama\_bulan,  
       COUNT(\*) AS jumlah\_pekerjaan,  
       SUM(f.jumlah\_rp) AS pendapatan  
FROM fact\_finishing f  
JOIN dim\_waktu w ON w.tanggal\_key \= f.tanggal\_key  
GROUP BY w.kuartal, w.bulan, w.nama\_bulan WITH ROLLUP;

\-- 2a. DRILL-DOWN level 1: pendapatan per jenis finishing  
SELECT d.jenis\_finishing,  
       COUNT(\*) AS jumlah\_pekerjaan,  
       SUM(f.jumlah\_rp) AS pendapatan,  
       ROUND(SUM(f.jumlah\_rp) \* 100 / (SELECT SUM(jumlah\_rp) FROM fact\_finishing), 1\) AS persen  
FROM fact\_finishing f  
JOIN dim\_finishing d ON d.finishing\_key \= f.finishing\_key  
GROUP BY d.jenis\_finishing  
ORDER BY pendapatan DESC;

\-- 2b. DRILL-DOWN level 2: rincian detail untuk jenis "Lipat"  
SELECT d.detail\_finishing, COUNT(\*) AS jumlah\_pekerjaan, SUM(f.jumlah\_rp) AS pendapatan  
FROM fact\_finishing f  
JOIN dim\_finishing d ON d.finishing\_key \= f.finishing\_key  
WHERE d.jenis\_finishing \= 'Lipat'  
GROUP BY d.detail\_finishing  
ORDER BY pendapatan DESC;

\-- 3\. SLICING: satu irisan saja (jenis \= Lipat), dilihat per bulan  
SELECT w.bulan, w.nama\_bulan, SUM(f.jumlah\_rp) AS pendapatan\_lipat  
FROM fact\_finishing f  
JOIN dim\_waktu w     ON w.tanggal\_key \= f.tanggal\_key  
JOIN dim\_finishing d ON d.finishing\_key \= f.finishing\_key  
WHERE d.jenis\_finishing \= 'Lipat'  
GROUP BY w.bulan, w.nama\_bulan  
ORDER BY w.bulan;

\-- 4\. DICING: filter dua dimensi sekaligus (jenis tertentu DAN kuartal tertentu)  
SELECT d.jenis\_finishing, w.kuartal, SUM(f.jumlah\_rp) AS pendapatan  
FROM fact\_finishing f  
JOIN dim\_waktu w     ON w.tanggal\_key \= f.tanggal\_key  
JOIN dim\_finishing d ON d.finishing\_key \= f.finishing\_key  
WHERE d.jenis\_finishing IN ('Lipat', 'Jahit Benang')  
  AND w.kuartal IN (3, 4\)  
GROUP BY d.jenis\_finishing, w.kuartal  
ORDER BY d.jenis\_finishing, w.kuartal;

\-- 5\. PIVOT: bulan sebagai baris, jenis finishing sebagai kolom  
SELECT w.bulan, w.nama\_bulan,  
  SUM(CASE WHEN d.jenis\_finishing \= 'Lipat'        THEN f.jumlah\_rp ELSE 0 END) AS lipat,  
  SUM(CASE WHEN d.jenis\_finishing \= 'Potong'       THEN f.jumlah\_rp ELSE 0 END) AS potong,  
  SUM(CASE WHEN d.jenis\_finishing \= 'Jahit Kawat'  THEN f.jumlah\_rp ELSE 0 END) AS jahit\_kawat,  
  SUM(CASE WHEN d.jenis\_finishing \= 'Bending'      THEN f.jumlah\_rp ELSE 0 END) AS bending,  
  SUM(CASE WHEN d.jenis\_finishing \= 'Wrapping'     THEN f.jumlah\_rp ELSE 0 END) AS wrapping,  
  SUM(CASE WHEN d.jenis\_finishing \= 'Jahit Benang' THEN f.jumlah\_rp ELSE 0 END) AS jahit\_benang,  
  SUM(CASE WHEN d.jenis\_finishing \= 'Lem'          THEN f.jumlah\_rp ELSE 0 END) AS lem,  
  SUM(f.jumlah\_rp) AS total  
FROM fact\_finishing f  
JOIN dim\_waktu w     ON w.tanggal\_key \= f.tanggal\_key  
JOIN dim\_finishing d ON d.finishing\_key \= f.finishing\_key  
GROUP BY w.bulan, w.nama\_bulan  
ORDER BY w.bulan;

\-- 6\. Top 10 pelanggan berdasarkan pendapatan  
SELECT p.nama\_pelanggan,  
       COUNT(DISTINCT f.no\_transaksi) AS jumlah\_transaksi,  
       SUM(f.jumlah\_rp) AS pendapatan  
FROM fact\_finishing f  
JOIN dim\_pelanggan p ON p.pelanggan\_key \= f.pelanggan\_key  
GROUP BY p.nama\_pelanggan  
ORDER BY pendapatan DESC  
LIMIT 10;

\-- 7\. Top 10 produk berdasarkan pendapatan  
SELECT pr.nama\_produk, COUNT(\*) AS jumlah\_pekerjaan, SUM(f.jumlah\_rp) AS pendapatan  
FROM fact\_finishing f  
JOIN dim\_produk pr ON pr.produk\_key \= f.produk\_key  
GROUP BY pr.nama\_produk  
ORDER BY pendapatan DESC  
LIMIT 10;
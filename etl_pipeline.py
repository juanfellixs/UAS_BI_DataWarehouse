import pandas as pd
from sqlalchemy import text

from db_connection import engine as engine_ops
from db_connection import config

from sqlalchemy.engine import URL
from sqlalchemy import create_engine

# Koneksi database Data Warehouse TiDB Cloud
dw_url = URL.create(
    drivername="mysql+pymysql",
    username=config["DB_USER"],
    password=config["DB_PASSWORD"],
    host=config["DB_HOST"],
    port=config["DB_PORT"],
    database="printing_dw",
)

engine_dw = create_engine(
    dw_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_timeout=30,
    connect_args={
        "connect_timeout": 10,
        "ssl": {
            "ca": config.get("DB_SSL_CA") or "certs/ca.pem"
        },
        "ssl_verify_cert": True,
        "ssl_verify_identity": True,
    },
)

# 4. Menguji kedua koneksi
def test_connections():
    try:
        with engine_ops.connect() as conn:
            print("Koneksi printing_ops berhasil!")

        with engine_dw.connect() as conn:
            print("Koneksi printing_dw berhasil!")

    except Exception as error:
        print("Koneksi gagal:", error)


# 5. Extract data dari database operasional
def extract_data():
    queries = {
        "pelanggan": "SELECT * FROM pelanggan",
        "produk": "SELECT * FROM produk",
        "finishing": "SELECT * FROM finishing",
        "transaksi": "SELECT * FROM transaksi",
        "transaksi_detail": "SELECT * FROM transaksi_detail"
    }

    data = {}

    with engine_ops.connect() as conn:
        for table, query in queries.items():
            data[table] = pd.read_sql(
                query,
                conn
            )

    print("\nHasil Extract Data:")

    for table, df in data.items():
        print(f"{table}: {len(df)} baris")

    return data


# 6. Memeriksa struktur data hasil Extract
def inspect_extracted_data(data):
    print("\nStruktur Data Hasil Extract:")

    for table, df in data.items():
        print(f"\nTabel: {table}")
        print("Kolom:", df.columns.tolist())
        print("Tipe data:")
        print(df.dtypes)


# 7. Transform data operasional
def transform_data(data):
    pelanggan = data["pelanggan"]
    produk = data["produk"]
    finishing = data["finishing"]
    transaksi = data["transaksi"]
    detail = data["transaksi_detail"]

    # 1. Menggabungkan detail dengan transaksi
    df = detail.merge(
        transaksi,
        on="transaksi_id",
        how="inner"
    )

    # 2. Menggabungkan data pelanggan
    df = df.merge(
        pelanggan,
        on="pelanggan_id",
        how="inner"
    )

    # 3. Menggabungkan data produk
    df = df.merge(
        produk,
        on="produk_id",
        how="inner"
    )

    # 4. Menggabungkan data finishing
    df = df.merge(
        finishing,
        on="finishing_id",
        how="inner"
    )

    # 5. Mengubah tipe data tanggal
    df["tanggal"] = pd.to_datetime(
        df["tanggal"],
        errors="raise"
    )

    
    # 6. Memeriksa nilai kosong
    kolom_yang_diperiksa = df.drop(
        columns=["source_row_no"],
        errors="ignore"
    )

    kolom_null = kolom_yang_diperiksa.columns[
        kolom_yang_diperiksa.isnull().any()
    ].tolist()

    if kolom_null:
        raise ValueError(
            f"Ditemukan nilai kosong pada kolom: {kolom_null}"
        )

    # 7. Memeriksa jumlah baris
    if len(df) != len(detail):
        raise ValueError(
            "Jumlah baris berubah setelah proses penggabungan."
        )

    # 8. Memeriksa perhitungan nilai finishing
    nilai_hitung = (
        df["harga_satuan"] * df["banyaknya_pcs"]
    ).clip(lower=df["biaya_minimum"])

    if not (
        (nilai_hitung.round(2) - df["jumlah_rp"].round(2))
        .abs()
        < 0.01
    ).all():
        raise ValueError(
            "Terdapat nilai finishing yang tidak sesuai perhitungan."
        )

    print("\nTransform berhasil!")
    print("Jumlah baris:", len(df))
    print("Total nilai finishing:", df["jumlah_rp"].sum())
    print("Jumlah pelanggan unik:", df["pelanggan_id"].nunique())
    print("Jumlah produk unik:", df["produk_id"].nunique())

    return df

def load_data(transformed_data):
    """
    Load hasil transformasi dari printing_ops ke printing_dw.
    Refresh staging dan fact, serta sinkronisasi dimensi.
    """

    # Kolom yang digunakan pada kedua tabel staging
    kolom_staging = [
        "tanggal",
        "no_transaksi",
        "pelanggan",
        "produk",
        "ukuran",
        "halaman",
        "jenis_finishing",
        "detail_finishing",
        "jumlah_unit",
        "satuan_unit",
        "banyaknya_pcs",
        "tarif_per_unit",
        "harga_satuan",
        "biaya_minimum",
        "jumlah_rp"
    ]

    # Pastikan data memiliki kolom yang dibutuhkan
    kolom_wajib = [
        "tanggal",
        "no_transaksi",
        "nama_pelanggan",
        "nama_produk",
        "ukuran",
        "halaman",
        "jenis_finishing",
        "detail_finishing",
        "jumlah_unit",
        "satuan_unit",
        "banyaknya_pcs",
        "tarif_per_unit",
        "harga_satuan",
        "biaya_minimum",
        "jumlah_rp"
    ]

    kolom_tidak_ada = [
        kolom for kolom in kolom_wajib
        if kolom not in transformed_data.columns
    ]

    if kolom_tidak_ada:
        raise ValueError(
            f"Kolom hasil transformasi tidak ditemukan: {kolom_tidak_ada}"
        )

    # Salin data agar DataFrame hasil transformasi asli tidak berubah
    df = transformed_data.copy()

    # Pastikan tanggal bertipe datetime
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="raise")
    df["tanggal_dt"] = df["tanggal"].dt.date

    # Susun ulang nama kolom sesuai struktur staging DW
    df_staging = df.rename(columns={
        "nama_pelanggan": "pelanggan",
        "nama_produk": "produk"
    })[kolom_staging + ["tanggal_dt"]]

    # Data untuk tabel raw: seluruh nilai disimpan sebagai teks
    df_raw = df_staging[kolom_staging].copy()
    df_raw["tanggal"] = df["tanggal"].dt.strftime("%d-%m-%Y")

    for kolom in kolom_staging:
        df_raw[kolom] = df_raw[kolom].astype("string")

    df_raw = df_raw.fillna("")

    # Format tanggal pada staging typed tetap mengikuti format sumber
    df_staging["tanggal"] = df["tanggal"].dt.strftime("%d-%m-%Y")

    # Siapkan data dimensi waktu
    nama_hari = {
        0: "Senin",
        1: "Selasa",
        2: "Rabu",
        3: "Kamis",
        4: "Jumat",
        5: "Sabtu",
        6: "Minggu"
    }

    nama_bulan = {
        1: "Januari",
        2: "Februari",
        3: "Maret",
        4: "April",
        5: "Mei",
        6: "Juni",
        7: "Juli",
        8: "Agustus",
        9: "September",
        10: "Oktober",
        11: "November",
        12: "Desember"
    }

    tanggal_unik = (
        df[["tanggal"]]
        .drop_duplicates()
        .copy()
    )

    tanggal_unik["tanggal_key"] = (
        tanggal_unik["tanggal"].dt.strftime("%Y%m%d").astype(int)
    )
    tanggal_unik["hari"] = tanggal_unik["tanggal"].dt.day
    tanggal_unik["nama_hari"] = (
        tanggal_unik["tanggal"].dt.day_of_week.map(nama_hari)
    )
    tanggal_unik["bulan"] = tanggal_unik["tanggal"].dt.month
    tanggal_unik["nama_bulan"] = (
        tanggal_unik["bulan"].map(nama_bulan)
    )
    tanggal_unik["kuartal"] = (
        tanggal_unik["tanggal"].dt.quarter
    )
    tanggal_unik["tahun"] = (
        tanggal_unik["tanggal"].dt.year
    )
    tanggal_unik["tanggal"] = tanggal_unik["tanggal"].dt.date

    data_waktu = tanggal_unik[[
        "tanggal_key",
        "tanggal",
        "hari",
        "nama_hari",
        "bulan",
        "nama_bulan",
        "kuartal",
        "tahun"
    ]].to_dict("records")

    # Siapkan data dimensi pelanggan
    data_pelanggan = (
        df[["nama_pelanggan"]]
        .drop_duplicates()
        .to_dict("records")
    )

    # Siapkan data dimensi produk
    data_produk = (
        df[["nama_produk", "ukuran", "halaman"]]
        .drop_duplicates()
        .to_dict("records")
    )

    # Siapkan data dimensi finishing
    data_finishing = (
        df[[
            "jenis_finishing",
            "detail_finishing",
            "satuan_unit"
        ]]
        .drop_duplicates()
        .to_dict("records")
    )

    print("\nMemulai proses Load...")

    # Seluruh operasi DML DW berada dalam satu transaksi
    with engine_dw.begin() as conn:

        # 1. Hapus data lama pada fact dan staging
        # Dimensi tidak dihapus agar surrogate key tetap terjaga.
        conn.execute(text("DELETE FROM fact_finishing"))
        conn.execute(text("DELETE FROM stg_finishing"))
        conn.execute(text("DELETE FROM stg_finishing_raw"))

        # 2. Load staging raw
        df_raw.to_sql(
            "stg_finishing_raw",
            con=conn,
            if_exists="append",
            index=False,
            chunksize=500,
            method="multi"
        )

        # 3. Load staging hasil transformasi
        df_staging.to_sql(
            "stg_finishing",
            con=conn,
            if_exists="append",
            index=False,
            chunksize=500,
            method="multi"
        )

        print("Staging berhasil dimuat.")

        # 4. Sinkronisasi dimensi waktu
        conn.execute(
            text("""
                INSERT INTO dim_waktu (
                    tanggal_key, tanggal, hari, nama_hari,
                    bulan, nama_bulan, kuartal, tahun
                )
                VALUES (
                    :tanggal_key, :tanggal, :hari, :nama_hari,
                    :bulan, :nama_bulan, :kuartal, :tahun
                )
                ON DUPLICATE KEY UPDATE
                    tanggal = VALUES(tanggal),
                    hari = VALUES(hari),
                    nama_hari = VALUES(nama_hari),
                    bulan = VALUES(bulan),
                    nama_bulan = VALUES(nama_bulan),
                    kuartal = VALUES(kuartal),
                    tahun = VALUES(tahun)
            """),
            data_waktu
        )

        # 5. Sinkronisasi dimensi pelanggan
        conn.execute(
            text("""
                INSERT INTO dim_pelanggan (nama_pelanggan)
                VALUES (:nama_pelanggan)
                ON DUPLICATE KEY UPDATE
                    nama_pelanggan = VALUES(nama_pelanggan)
            """),
            data_pelanggan
        )

        # 6. Sinkronisasi dimensi produk
        conn.execute(
            text("""
                INSERT INTO dim_produk (
                    nama_produk, ukuran, halaman
                )
                VALUES (
                    :nama_produk, :ukuran, :halaman
                )
                ON DUPLICATE KEY UPDATE
                    nama_produk = VALUES(nama_produk)
            """),
            data_produk
        )

        # 7. Sinkronisasi dimensi finishing
        conn.execute(
            text("""
                INSERT INTO dim_finishing (
                    jenis_finishing,
                    detail_finishing,
                    satuan_unit
                )
                VALUES (
                    :jenis_finishing,
                    :detail_finishing,
                    :satuan_unit
                )
                ON DUPLICATE KEY UPDATE
                    jenis_finishing = VALUES(jenis_finishing)
            """),
            data_finishing
        )

        print("Dimensi berhasil disinkronisasi.")

        # 8. Load tabel fakta dengan menghubungkan staging
        # ke empat tabel dimensi.
        conn.execute(text("""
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
                AND f.satuan_unit = s.satuan_unit
            JOIN dim_waktu w
                ON w.tanggal = s.tanggal_dt
        """))

        # 9. Validasi hasil Load sebelum transaksi di-commit
        hasil = conn.execute(text("""
            SELECT
                COUNT(*) AS jumlah_baris,
                COALESCE(SUM(jumlah_rp), 0) AS total_nilai
            FROM fact_finishing
        """)).mappings().one()

        jumlah_fakta = hasil["jumlah_baris"]
        total_fakta = float(hasil["total_nilai"])

        jumlah_sumber = len(df)
        total_sumber = round(float(df["jumlah_rp"].sum()), 2)

        print("\nHasil validasi Load:")
        print(f"Jumlah baris sumber : {jumlah_sumber}")
        print(f"Jumlah baris fakta  : {jumlah_fakta}")
        print(f"Total nilai sumber  : Rp{total_sumber:,.2f}")
        print(f"Total nilai fakta   : Rp{total_fakta:,.2f}")

        # Jika hasil tidak cocok, transaksi dibatalkan
        if jumlah_fakta != jumlah_sumber:
            raise ValueError(
                "Validasi gagal: jumlah baris fakta tidak sama "
                "dengan jumlah baris sumber."
            )

        if round(total_fakta, 2) != total_sumber:
            raise ValueError(
                "Validasi gagal: total nilai fakta tidak sama "
                "dengan total nilai sumber."
            )

    # Bagian ini berjalan setelah transaksi berhasil di-commit
    print("\nLOAD BERHASIL!")
    print("Data staging, dimensi, dan fakta berhasil diperbarui.")


def jalankan_etl():
    """
    Menjalankan pipeline ETL dari aplikasi Streamlit
    maupun eksekusi langsung Python.
    """

    test_connections()

    extracted_data = extract_data()
    inspect_extracted_data(extracted_data)

    transformed_data = transform_data(extracted_data)

    load_data(transformed_data)

    return {
        "status": "berhasil",
        "jumlah_baris": len(transformed_data),
        "total_nilai": float(
            transformed_data["jumlah_rp"].sum()
        )
    }


if __name__ == "__main__":
    hasil = jalankan_etl()

    print("\nETL SELESAI!")
    print("Jumlah baris:", hasil["jumlah_baris"])
    print("Total nilai:", hasil["total_nilai"])
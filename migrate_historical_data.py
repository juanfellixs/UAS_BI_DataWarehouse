
from sqlalchemy import create_engine, text, URL
from db_connection import engine as engine_cloud

# ==================================================
# 1. DATABASE SUMBER: MYSQL LOKAL
# ==================================================

local_url = URL.create(
    drivername="mysql+pymysql",
    username="root",
    password="root",
    host="127.0.0.1",
    port=3306,
    database="printing_ops"
)

engine_local = create_engine(
    local_url,
    pool_pre_ping=True
)

# ==================================================
# 2. DAFTAR TABEL DAN TARGET JUMLAH DATA
# ==================================================

tables = [
    "pelanggan",
    "produk",
    "finishing",
    "ref_tarif_finishing",
    "ref_faktor_qty",
    "transaksi",
    "transaksi_detail"
]

expected_counts = {
    "pelanggan": 181,
    "produk": 20,
    "finishing": 29,
    "ref_tarif_finishing": 7,
    "ref_faktor_qty": 6,
    "transaksi": 789,
    "transaksi_detail": 1347
}

# ==================================================
# 3. PROSES MIGRASI
# ==================================================

try:
    with engine_local.connect() as source:

        with engine_cloud.begin() as target:

            # Pastikan semua tabel cloud kosong
            for table in tables:
                count = target.execute(
                    text(f"SELECT COUNT(*) FROM `{table}`")
                ).scalar_one()

                if count != 0:
                    raise ValueError(
                        f"Tabel {table} tidak kosong. "
                        "Migrasi dihentikan untuk mencegah duplikasi."
                    )

            print("Pemeriksaan database tujuan berhasil.")
            print("Memulai migrasi...\n")

            # Salin data berdasarkan urutan foreign key
            for table in tables:

                rows = source.execute(
                    text(f"SELECT * FROM `{table}`")
                ).mappings().all()

                if len(rows) != expected_counts[table]:
                    raise ValueError(
                        f"Jumlah data {table} tidak sesuai. "
                        f"Ditemukan {len(rows)}, "
                        f"seharusnya {expected_counts[table]}."
                    )

                if rows:
                    columns = list(rows[0].keys())

                    column_sql = ", ".join(
                        f"`{column}`" for column in columns
                    )

                    value_sql = ", ".join(
                        f":{column}" for column in columns
                    )

                    insert_query = text(
                        f"INSERT INTO `{table}` "
                        f"({column_sql}) VALUES ({value_sql})"
                    )

                    target.execute(insert_query, rows)

                print(
                    f"Berhasil menyalin {table}: "
                    f"{len(rows)} baris"
                )

            # ==================================================
            # 4. VERIFIKASI HASIL MIGRASI
            # ==================================================

            print("\nVERIFIKASI DATA CLOUD")

            total_rows = 0

            for table in tables:

                actual_count = target.execute(
                    text(f"SELECT COUNT(*) FROM `{table}`")
                ).scalar_one()

                expected = expected_counts[table]

                if actual_count != expected:
                    raise ValueError(
                        f"Verifikasi gagal pada {table}. "
                        f"Target: {expected}, aktual: {actual_count}"
                    )

                total_rows += actual_count

                print(
                    f"{table}: {actual_count} / {expected} - OK"
                )

            if total_rows != 2379:
                raise ValueError(
                    f"Total data tidak sesuai: {total_rows}"
                )

    print("\n===================================")
    print("MIGRASI BERHASIL!")
    print(f"Total data berhasil dipindahkan: {total_rows}")
    print("===================================")

except Exception as error:
    print("\nMIGRASI GAGAL!")
    print("Transaksi database dibatalkan (rollback).")
    print("Penyebab:", error)
    raise

finally:
    engine_local.dispose()

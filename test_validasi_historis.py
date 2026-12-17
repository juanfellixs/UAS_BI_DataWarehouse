
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP
from db_connection import engine


# Mengambil data transaksi historis beserta referensi tarif
query = """
SELECT
    d.detail_id,
    f.jenis_finishing,
    d.jumlah_unit,
    d.banyaknya_pcs,
    d.tarif_per_unit,
    d.harga_satuan,
    d.biaya_minimum,
    d.jumlah_rp,
    r.tarif_dasar,
    r.biaya_minimum AS biaya_minimum_ref,
    q.faktor
FROM printing_ops.transaksi_detail d
JOIN printing_ops.finishing f
    ON d.finishing_id = f.finishing_id
JOIN printing_ops.ref_tarif_finishing r
    ON f.jenis_finishing = r.jenis_finishing
JOIN printing_ops.ref_faktor_qty q
    ON d.banyaknya_pcs >= q.qty_min
    AND (q.qty_max IS NULL OR d.banyaknya_pcs <= q.qty_max)
ORDER BY d.detail_id
"""

df = pd.read_sql(query, engine)

hasil = []

for _, row in df.iterrows():

    tarif_dasar = Decimal(str(row["tarif_dasar"]))
    faktor = Decimal(str(row["faktor"]))
    jumlah_unit = Decimal(str(row["jumlah_unit"]))
    banyaknya_pcs = Decimal(str(row["banyaknya_pcs"]))
    biaya_minimum = Decimal(str(row["biaya_minimum_ref"]))

    # Menghitung tarif per unit dengan pembulatan Excel
    tarif_hitung = (
        (tarif_dasar * faktor / Decimal("5"))
        .quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        * Decimal("5")
    )

    # Menghitung harga satuan dan jumlah akhir
    harga_hitung = tarif_hitung * jumlah_unit

    jumlah_hitung = max(
        harga_hitung * banyaknya_pcs,
        biaya_minimum
    )

    hasil.append({
        "tarif_cocok": abs(
            tarif_hitung - Decimal(str(row["tarif_per_unit"]))
        ) <= Decimal("0.01"),

        "harga_cocok": abs(
            harga_hitung - Decimal(str(row["harga_satuan"]))
        ) <= Decimal("0.01"),

        "jumlah_cocok": abs(
            jumlah_hitung - Decimal(str(row["jumlah_rp"]))
        ) <= Decimal("0.01"),

        "detail_id": row["detail_id"],
        "jenis_finishing": row["jenis_finishing"],
        "tarif_historis": row["tarif_per_unit"],
        "tarif_hitung": float(tarif_hitung),
        "harga_historis": row["harga_satuan"],
        "harga_hitung": float(harga_hitung),
        "jumlah_historis": row["jumlah_rp"],
        "jumlah_hitung": float(jumlah_hitung)
    })


hasil_df = pd.DataFrame(hasil)

print("\n=== HASIL VALIDASI HISTORIS ===")
print(f"Total baris diuji : {len(hasil_df)}")
print(f"Tarif cocok       : {hasil_df['tarif_cocok'].sum()}")
print(f"Harga satuan cocok: {hasil_df['harga_cocok'].sum()}")
print(f"Jumlah akhir cocok: {hasil_df['jumlah_cocok'].sum()}")

# Menampilkan seluruh baris yang memiliki ketidaksesuaian
tidak_cocok = hasil_df[
    ~hasil_df["tarif_cocok"]
    | ~hasil_df["harga_cocok"]
    | ~hasil_df["jumlah_cocok"]
]

print(f"\nJumlah baris tidak cocok: {len(tidak_cocok)}")

if not tidak_cocok.empty:
    print("\nContoh ketidaksesuaian:")
    print(tidak_cocok.head(10).to_string(index=False))
else:
    print("\nSELURUH PERHITUNGAN HISTORIS COCOK.")

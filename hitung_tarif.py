
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP
from db_connection import engine


def ambil_referensi_tarif():
    """Mengambil tarif dasar dan faktor jumlah cetak dari printing_ops."""

    query_tarif = """
        SELECT jenis_finishing, tarif_dasar, biaya_minimum, status_tarif
        FROM printing_ops.ref_tarif_finishing
    """

    query_faktor = """
        SELECT qty_min, qty_max, faktor
        FROM printing_ops.ref_faktor_qty
        ORDER BY qty_min
    """

    tarif = pd.read_sql(query_tarif, engine)
    faktor = pd.read_sql(query_faktor, engine)

    return tarif, faktor


def hitung_tarif(jenis_finishing, jumlah_unit, banyaknya_pcs):
    """Menghitung tarif otomatis berdasarkan referensi database."""

    if jumlah_unit <= 0 or banyaknya_pcs <= 0:
        raise ValueError("Jumlah unit dan banyaknya pcs harus lebih dari 0.")

    tarif, faktor = ambil_referensi_tarif()

    data_tarif = tarif[
        tarif["jenis_finishing"] == jenis_finishing
    ]

    if data_tarif.empty:
        raise ValueError(f"Tarif {jenis_finishing} tidak ditemukan.")

    tarif_dasar = float(data_tarif.iloc[0]["tarif_dasar"])
    biaya_minimum = float(data_tarif.iloc[0]["biaya_minimum"])

    data_faktor = faktor[
        (faktor["qty_min"] <= banyaknya_pcs) &
        (
            faktor["qty_max"].isna() |
            (faktor["qty_max"] >= banyaknya_pcs)
        )
    ]

    if len(data_faktor) != 1:
        raise ValueError("Faktor jumlah cetak tidak ditemukan atau ambigu.")

    faktor_qty = float(data_faktor.iloc[0]["faktor"])

    # Tarif per unit dibulatkan ke kelipatan Rp5
    tarif_per_unit = (
    (Decimal(str(tarif_dasar)) * Decimal(str(faktor_qty)) / Decimal("5"))
    .quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    * Decimal("5"))

    # Perhitungan harga satuan dan nilai akhir
    jumlah_unit_decimal = Decimal(str(jumlah_unit))
    banyaknya_pcs_decimal = Decimal(str(banyaknya_pcs))
    biaya_minimum_decimal = Decimal(str(biaya_minimum))
    
    harga_satuan = tarif_per_unit * jumlah_unit_decimal
    
    total_sebelum_minimum = (
        harga_satuan * banyaknya_pcs_decimal
    )
    
    jumlah_rp = max(
        total_sebelum_minimum,
        biaya_minimum_decimal
    )

    return {
        "jenis_finishing": jenis_finishing,
        "tarif_dasar": tarif_dasar,
        "faktor_qty": faktor_qty,
        "tarif_per_unit": float(tarif_per_unit),
        "jumlah_unit": float(jumlah_unit_decimal),
        "harga_satuan": float(harga_satuan),
        "banyaknya_pcs": int(banyaknya_pcs),
        "biaya_minimum": float(biaya_minimum_decimal),
        "jumlah_rp": float(jumlah_rp),
        "status_tarif": data_tarif.iloc[0]["status_tarif"]
    }

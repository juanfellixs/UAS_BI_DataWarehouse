from hitung_tarif import hitung_tarif

hasil = hitung_tarif(
    jenis_finishing="Jahit Kawat",
    jumlah_unit=2,
    banyaknya_pcs=300
)

for kunci, nilai in hasil.items():
    print(f"{kunci}: {nilai}")

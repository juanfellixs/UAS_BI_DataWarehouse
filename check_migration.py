
from pathlib import Path
import pandas as pd

# Membaca dataset historis
BASE_DIR = Path(__file__).resolve().parent

file_path = (
    BASE_DIR / "referensi" /
    "Dataset_Percetakan_Jan-Nov.xlsx"
)

df = pd.read_excel(
    file_path,
    sheet_name="Data Finishing",
    dtype={"No Transaksi": str}
)

# Pemeriksaan struktur dan jumlah data
print("Jumlah baris:", len(df))
print("Jumlah kolom:", len(df.columns))
print("Jumlah pelanggan:", df["Pelanggan"].nunique())

print(
    "Jumlah kombinasi produk:",
    df[["Produk", "Ukuran", "Halaman"]]
    .drop_duplicates().shape[0]
)

print(
    "Jumlah kombinasi finishing:",
    df[["Jenis Finishing", "Detail Finishing", "Satuan Unit"]]
    .drop_duplicates().shape[0]
)

print(
    "Jumlah transaksi:",
    df[["Tanggal", "No Transaksi"]]
    .drop_duplicates().shape[0]
)

print("Total nilai finishing:", df["Jumlah (Rp)"].sum())

print("\nJumlah nilai kosong:")
print(df.isna().sum())

print("\nContoh nomor transaksi:")
print(df["No Transaksi"].head())

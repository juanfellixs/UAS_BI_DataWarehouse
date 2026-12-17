
import pandas as pd
from db_connection import engine

# Membaca data dari tabel fakta
query = """
SELECT *
FROM printing_dw.fact_finishing
LIMIT 5;
"""

df = pd.read_sql(query, engine)

print("Preview data fact_finishing:")
print(df)

# Validasi jumlah baris dan total nilai
query_validasi = """
SELECT
    COUNT(*) AS jumlah_baris,
    SUM(jumlah_rp) AS total_finishing
FROM printing_dw.fact_finishing;
"""

hasil = pd.read_sql(query_validasi, engine)

print("\nHasil validasi:")
print(hasil)

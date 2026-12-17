import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from db_connection import engine
from ui_shared import render_header, render_navigasi, terapkan_tema

st.set_page_config(
    page_title="Dashboard BI Percetakan CV. XYZ",
    page_icon="🖨️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ---------------------------------------------------------------------------
# Palet warna (mengikuti .streamlit/config.toml, dengan nilai cadangan)
# ---------------------------------------------------------------------------
def tema(nama, bawaan):
    try:
        nilai = st.get_option(f"theme.{nama}")
    except Exception:
        nilai = None
    return nilai or bawaan


BIRU = tema("primaryColor", "#2563EB")
TEKS = tema("textColor", "#1E293B")
GARIS = tema("borderColor", "#E2E8F0")
TEKS2 = "#64748B"
BIRU_MUDA = "#93C5FD"
ORANYE = "#F59E0B"
ABU = "#CBD5E1"
# Semua warna cukup tua agar teks putih di dalam irisan donut tetap terbaca
PALET_FIN = [BIRU, "#0F766E", "#D97706", "#1E40AF", "#0E7490", "#475569", "#3B82F6"]

# ---------------------------------------------------------------------------
# CSS: skala tipografi, tema terang paksa, dan responsif
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    :root {color-scheme: light;}
    .stApp {background:#F8FAFC;}
    .stApp :where(p, label, li, h1, h2, h3, h4) {color:#1E293B;}
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
        color:#64748B !important; font-size:0.8rem !important;}

    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"] {display:none;}
    header[data-testid="stHeader"] {background:transparent;}
    .block-container {padding-top:1.4rem; padding-bottom:3rem; max-width:1400px;}

    /* Panel */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background:#FFFFFF; border:1px solid #E2E8F0 !important; border-radius:12px !important;}

    /* Widget: label, input, dropdown, tag, tombol */
    [data-testid="stWidgetLabel"] p {color:#475569 !important; font-size:0.8rem; font-weight:600;}
    [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div {
        background:#FFFFFF !important; border-color:#CBD5E1 !important; color:#1E293B !important;}
    [data-baseweb="input"] input, [data-baseweb="base-input"] input, [data-baseweb="select"] input {
        color:#1E293B !important; -webkit-text-fill-color:#1E293B !important; font-size:0.88rem;}
    [data-baseweb="select"] [class*="placeholder"], input::placeholder {color:#94A3B8 !important;}
    [data-baseweb="popover"], [data-baseweb="popover"] ul, [data-baseweb="menu"],
    [data-baseweb="calendar"] {background:#FFFFFF !important; color:#1E293B !important;}
    [data-baseweb="menu"] li, [data-baseweb="menu"] li * {color:#1E293B !important; font-size:0.88rem;}
    [data-baseweb="menu"] li:hover {background:#F1F5F9 !important;}
    [data-baseweb="calendar"] * {color:#1E293B;}
    [data-baseweb="tag"] {background:#DBEAFE !important; border-radius:6px;}
    [data-baseweb="tag"], [data-baseweb="tag"] span {color:#1E40AF !important; font-size:0.8rem;}
    [data-baseweb="tag"] svg {fill:#1E40AF !important;}

    .stButton button {background:#FFFFFF; border:1px solid #CBD5E1; border-radius:8px;
        min-height:2.5rem;}
    .stButton button p {color:#1E293B !important; font-size:0.88rem; font-weight:600;}
    .stButton button:hover {border-color:#2563EB; background:#EFF6FF;}
    .stButton button:hover p {color:#2563EB !important;}
    .stDownloadButton button {background:#2563EB; border:1px solid #2563EB; border-radius:8px;
        min-height:2.5rem;}
    .stDownloadButton button p {color:#FFFFFF !important; font-size:0.88rem; font-weight:600;}
    .stDownloadButton button:hover {background:#1D4ED8; border-color:#1D4ED8;}

    button[data-baseweb="tab"] p {color:#64748B !important; font-size:0.9rem; font-weight:600;}
    button[data-baseweb="tab"][aria-selected="true"] p {color:#2563EB !important;}
    [data-baseweb="tab-highlight"] {background:#2563EB !important;}
    [data-baseweb="tab-border"] {background:#E2E8F0 !important;}

    /* Header */
    .hero {position:relative; display:flex; justify-content:space-between; align-items:center;
        gap:1rem; flex-wrap:wrap; padding:1.2rem 1.4rem 1.2rem 1.8rem; border:1px solid #E2E8F0;
        border-radius:14px; background:linear-gradient(135deg,#FFFFFF 0%,#EFF6FF 100%);
        box-shadow:0 1px 2px rgba(15,23,42,0.04); margin-bottom:0.9rem; overflow:hidden;}
    .hero::before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px;
        background:linear-gradient(180deg,#2563EB 0%,#0F766E 100%);}
    .hero-title {font-size:clamp(1.45rem, 2.6vw, 1.9rem); font-weight:700; color:#1E293B; line-height:1.2;}
    .hero-sub {font-size:clamp(0.92rem, 1.4vw, 1.02rem); font-weight:600; color:#2563EB; margin-top:2px;}
    .hero-desc {font-size:0.85rem; color:#64748B; margin-top:6px; line-height:1.45;}
    .hero-badge {background:#FFFFFF; border:1px solid #E2E8F0; border-radius:10px; padding:0.55rem 0.9rem;}
    .hero-badge span {display:block; font-size:0.7rem; color:#64748B; text-transform:uppercase;
        letter-spacing:0.04em;}
    .hero-badge b {font-size:0.9rem; color:#1E293B;}

    /* Chip seleksi */
    .chip {display:inline-block; background:#DBEAFE; color:#1E40AF; border-radius:999px;
        padding:2px 10px; font-size:0.78rem; margin:2px 6px 2px 0; line-height:1.5;}
    .chip-label {font-size:0.78rem; color:#64748B; margin-right:6px; font-weight:600;}

    /* KPI dan insight (grid responsif) */
    .kpi-grid {display:grid; grid-template-columns:repeat(5, minmax(0,1fr)); gap:0.75rem;}
    .kpi {background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; padding:0.85rem 1rem;
        box-shadow:0 1px 2px rgba(15,23,42,0.04); min-width:0;}
    .kpi.utama {background:linear-gradient(135deg,#FFFFFF 0%,#EFF6FF 100%);}
    .kpi-top {display:flex; justify-content:space-between; align-items:center; gap:0.5rem;}
    .kpi-label {font-size:0.78rem; font-weight:600; color:#64748B;}
    .kpi-icon {flex:0 0 auto; width:30px; height:30px; border-radius:8px; background:#DBEAFE;
        color:#2563EB; display:flex; align-items:center; justify-content:center;}
    .kpi-icon svg {width:17px; height:17px;}
    .kpi-value {font-size:clamp(1.15rem, 1.7vw, 1.5rem); font-weight:700; color:#1E293B;
        margin-top:0.4rem; line-height:1.2; overflow-wrap:anywhere;}
    .kpi-note {font-size:0.74rem; color:#64748B; margin-top:0.25rem; line-height:1.35;}

    .insight-grid {display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:0.75rem;}
    .insight {background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; padding:0.9rem 1rem;
        border-top:3px solid #2563EB; min-width:0;}
    .insight-label {font-size:0.78rem; color:#64748B; font-weight:600;}
    .insight-value {font-size:clamp(1rem, 1.3vw, 1.12rem); font-weight:700; color:#1E293B;
        margin-top:0.25rem; line-height:1.3; overflow-wrap:anywhere;}
    .insight-sub {font-size:0.82rem; color:#475569; margin-top:0.25rem; line-height:1.35;}

    /* Judul */
    .card-title {font-size:1rem; font-weight:700; color:#1E293B; line-height:1.3;}
    .card-sub {font-size:0.8rem; color:#64748B; margin-bottom:0.3rem; line-height:1.4;}
    .section-title {font-size:1.12rem; font-weight:700; color:#1E293B; margin:1.3rem 0 0.1rem 0;}
    .section-sub {font-size:0.85rem; color:#64748B; margin-bottom:0.55rem; line-height:1.4;}
    .mini-title {font-size:0.92rem; font-weight:600; color:#1E293B; margin-bottom:0.4rem;}

    /* Tabel ranking HTML (selalu terang, bisa digeser) */
    .tbl-wrap {max-height:420px; overflow:auto; border:1px solid #E2E8F0; border-radius:10px;
        background:#FFFFFF;}
    .tbl {width:100%; min-width:520px; border-collapse:collapse; font-size:0.82rem; color:#1E293B;}
    .tbl th {position:sticky; top:0; background:#F1F5F9; color:#64748B; font-size:0.72rem;
        text-transform:uppercase; letter-spacing:0.03em; padding:0.55rem 0.6rem; text-align:left;
        border-bottom:1px solid #E2E8F0; white-space:nowrap;}
    .tbl td {padding:0.5rem 0.6rem; border-bottom:1px solid #F1F5F9; vertical-align:top;}
    .tbl tr:last-child td {border-bottom:none;}
    .tbl td.c {text-align:center; color:#64748B; width:3.2rem;}
    .tbl td.nm {min-width:150px; white-space:normal; word-break:break-word; font-weight:500;}
    .tbl td.n, .tbl th.n {text-align:right; white-space:nowrap;}
    .tbl th.c {text-align:center;}

    /* Responsif */
    @media (max-width: 1100px) {
        .kpi-grid {grid-template-columns:repeat(3, minmax(0,1fr));}
        .insight-grid {grid-template-columns:repeat(2, minmax(0,1fr));}
    }
    @media (max-width: 900px) {
        [data-testid="stHorizontalBlock"] {flex-wrap:wrap !important;}
        [data-testid="stColumn"], [data-testid="column"] {
            flex:1 1 100% !important; min-width:100% !important;}
    }
    @media (min-width: 561px) and (max-width: 900px) {
        [data-testid="stHorizontalBlock"]:has([data-testid="stDateInput"]) > [data-testid="stColumn"],
        [data-testid="stHorizontalBlock"]:has([data-testid="stDateInput"]) > [data-testid="column"] {
            flex:1 1 calc(50% - 1rem) !important; min-width:calc(50% - 1rem) !important;}
    }
    @media (max-width: 700px) {
        .kpi-grid {grid-template-columns:repeat(2, minmax(0,1fr));}
        .kpi-grid .kpi:first-child {grid-column:1 / -1;}
    }
    @media (max-width: 640px) {
        .block-container {padding-left:0.8rem; padding-right:0.8rem;}
        .hero {padding:1rem 1rem 1rem 1.4rem;}
        .section-title {margin-top:1.1rem;}
    }
    @media (max-width: 520px) {
        .insight-grid {grid-template-columns:1fr;}
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Tema dan navigasi bersama
terapkan_tema()
render_navigasi()

BULAN = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
    7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des",
}
BULAN_PENUH = {
    1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni",
    7: "Juli", 8: "Agustus", 9: "September", 10: "Oktober", 11: "November", 12: "Desember",
}
FONT = "Source Sans Pro, Segoe UI, Arial, sans-serif"
LANGKAH = [1e5, 2e5, 5e5, 1e6, 2e6, 5e6, 1e7, 2e7, 5e7, 1e8, 2e8, 5e8, 1e9, 2e9, 5e9]

IKON = {
    "nilai": '<path d="M3 7h18v12H3z"/><path d="M3 7l2-3h14l2 3"/><circle cx="16" cy="13" r="1.5"/>',
    "transaksi": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "baris": '<path d="M8 6h13M8 12h13M8 18h13"/><circle cx="4" cy="6" r="1"/>'
             '<circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    "pelanggan": '<circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-3.5 3-6 7-6s7 2.5 7 6"/>'
                 '<circle cx="17" cy="9" r="2.5"/><path d="M17 14c3 0 5 2 5 5"/>',
    "produk": '<path d="M12 3l9 5v8l-9 5-9-5V8z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
}

# Peringatan jika tema terang belum terbaca dari .streamlit/config.toml
if tema("base", "light") != "light":
    st.warning(
        "Tema terang belum terbaca. Pastikan file bernama persis .streamlit/config.toml "
        "(bukan comfig.toml atau config.toml.txt) berisi base = \"light\", "
        "lalu hentikan dan jalankan ulang Streamlit."
    )


# ---------------------------------------------------------------------------
# Fungsi format
# ---------------------------------------------------------------------------
def angka(x):
    return f"{x:,.0f}".replace(",", ".")


def rupiah(x):
    return "Rp" + angka(x)


def rupiah_singkat(x):
    if x >= 1_000_000_000:
        return "Rp" + f"{x / 1_000_000_000:.2f}".replace(".", ",") + " M"
    if x >= 1_000_000:
        return "Rp" + f"{x / 1_000_000:.1f}".replace(".", ",") + " jt"
    return rupiah(x)


def persen(x):
    return f"{x:.1f}".replace(".", ",") + "%"


def tanggal_id(d):
    return f"{d.day} {BULAN_PENUH[d.month]} {d.year}"


def pendekkan(teks, maks):
    teks = str(teks)
    return teks if len(teks) <= maks else teks[: maks - 1].rstrip() + "…"


def label_rp(v):
    if v == 0:
        return "0"
    if v >= 1_000_000_000:
        return f"{v / 1e9:g}".replace(".", ",") + " M"
    if v >= 1_000_000:
        return f"{v / 1e6:g}".replace(".", ",") + " jt"
    return f"{v / 1e3:g}".replace(".", ",") + " rb"


def sumbu_rupiah(maks):
    maks = max(float(maks), 1.0)
    langkah = next((s for s in LANGKAH if maks / s <= 5), LANGKAH[-1])
    n = int(maks // langkah) + 2
    nilai = [i * langkah for i in range(n + 1)]
    return dict(tickmode="array", tickvals=nilai, ticktext=[label_rp(v) for v in nilai])


# ---------------------------------------------------------------------------
# Pengambilan data (definisi data tidak diubah)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=300)
def ambil_data():
    query = """
        SELECT
            f.finishing_id,
            f.no_transaksi,
            f.tanggal_key,
            w.tanggal,
            w.bulan,
            w.tahun,
            f.pelanggan_key,
            p.nama_pelanggan,
            f.produk_key,
            pr.nama_produk,
            pr.ukuran,
            pr.halaman,
            fn.jenis_finishing,
            fn.detail_finishing,
            fn.satuan_unit,
            f.jumlah_unit,
            f.banyaknya_pcs,
            f.jumlah_rp
        FROM printing_dw.fact_finishing f
        JOIN printing_dw.dim_waktu w
            ON f.tanggal_key = w.tanggal_key
        JOIN printing_dw.dim_pelanggan p
            ON f.pelanggan_key = p.pelanggan_key
        JOIN printing_dw.dim_produk pr
            ON f.produk_key = pr.produk_key
        JOIN printing_dw.dim_finishing fn
            ON f.finishing_key = fn.finishing_key
    """
    d = pd.read_sql(query, engine)
    d["tanggal"] = pd.to_datetime(d["tanggal"])
    d["jumlah_rp"] = pd.to_numeric(d["jumlah_rp"], errors="coerce").fillna(0).astype(float)
    d["ym"] = d["tahun"] * 100 + d["bulan"]
    d["label_bulan"] = d["bulan"].map(BULAN) + " " + d["tahun"].astype(str)
    # transaksi unik = tanggal + nomor transaksi
    d["transaksi_id"] = d["tanggal_key"].astype(str) + "|" + d["no_transaksi"].astype(str)
    # kombinasi produk = nama + ukuran + halaman
    d["produk_label"] = (
        d["nama_produk"].astype(str) + " | "
        + d["ukuran"].astype(str) + " | "
        + d["halaman"].astype(str) + " hlm"
    )
    return d


try:
    df = ambil_data()
except Exception as error:
    st.error(f"Gagal memuat data dari database: {error}")
    st.stop()

if df.empty:
    st.warning("Data pada Data Warehouse belum tersedia.")
    st.stop()

tgl_min = df["tanggal"].min().date()
tgl_max = df["tanggal"].max().date()

bulan_df = df[["ym", "label_bulan"]].drop_duplicates().sort_values("ym")
LABEL_KE_YM = dict(zip(bulan_df["label_bulan"], bulan_df["ym"]))
YM_KE_LABEL = dict(zip(bulan_df["ym"], bulan_df["label_bulan"]))

# Warna jenis finishing tetap (urut nilai total) agar konsisten di semua grafik
urutan_warna = df.groupby("jenis_finishing")["jumlah_rp"].sum().sort_values(ascending=False).index
WARNA_FIN = {j: PALET_FIN[i % len(PALET_FIN)] for i, j in enumerate(urutan_warna)}

# ---------------------------------------------------------------------------
# State, callback, dan seleksi grafik
# ---------------------------------------------------------------------------
if "versi" not in st.session_state:
    st.session_state["versi"] = 0
if "f_tanggal" not in st.session_state:
    st.session_state["f_tanggal"] = (tgl_min, tgl_max)
for nama in ("f_finishing", "f_pelanggan", "f_produk"):
    st.session_state.setdefault(nama, [])


def bersihkan_seleksi():
    # key grafik baru, sehingga seleksi lama pada grafik hilang
    st.session_state["versi"] += 1


def reset_semua():
    st.session_state["f_tanggal"] = (tgl_min, tgl_max)
    st.session_state["f_finishing"] = []
    st.session_state["f_pelanggan"] = []
    st.session_state["f_produk"] = []
    st.session_state["versi"] += 1


V = st.session_state["versi"]
KEY_BULAN = f"grafik_bulan_{V}"
KEY_DONUT = f"grafik_donut_{V}"
KEY_FIN = f"grafik_finishing_{V}"
KEY_PEL = f"grafik_pelanggan_{V}"
KEY_PROD = f"grafik_produk_{V}"


def titik(key):
    try:
        return st.session_state[key]["selection"]["points"]
    except (KeyError, TypeError):
        return []


def ambil(key, sumbu):
    hasil = [p.get(sumbu) for p in titik(key)]
    return list(dict.fromkeys(v for v in hasil if v is not None))


def ambil_donut():
    urutan = st.session_state.get("urutan_donut", [])
    hasil = []
    for p in titik(KEY_DONUT):
        nama = p.get("label")
        if nama is None and p.get("point_index") is not None:
            i = p["point_index"]
            if 0 <= i < len(urutan):
                nama = urutan[i]
        if nama:
            hasil.append(nama)
    return hasil


# Seleksi grafik dari run sebelumnya
pilih = {
    "bulan": [LABEL_KE_YM[v] for v in ambil(KEY_BULAN, "x") if v in LABEL_KE_YM],
    "finishing": list(dict.fromkeys(ambil(KEY_FIN, "y") + ambil_donut())),
    "pelanggan": ambil(KEY_PEL, "y"),
    "produk": ambil(KEY_PROD, "y"),
}

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
render_header(
    "Dashboard Business Intelligence Percetakan CV. XYZ",
    "Analisis Kinerja dan Pekerjaan Finishing",
    [("Periode data tersedia", f"{tanggal_id(tgl_min)} – {tanggal_id(tgl_max)}")],
)

# ---------------------------------------------------------------------------
# Filter global (di bawah header)
# ---------------------------------------------------------------------------
with st.container(border=True):
    c1, c2, c3, c4, c5 = st.columns([1.25, 1.2, 1.45, 1.7, 0.6], gap="small", vertical_alignment="bottom")
    with c1:
        rentang = st.date_input(
            "Rentang tanggal",
            min_value=tgl_min,
            max_value=tgl_max,
            key="f_tanggal",
            format="DD/MM/YYYY",
            on_change=bersihkan_seleksi,
        )
    with c2:
        f_finishing = st.multiselect(
            "Jenis finishing",
            sorted(df["jenis_finishing"].unique()),
            key="f_finishing",
            placeholder="Semua jenis",
            on_change=bersihkan_seleksi,
        )
    with c3:
        f_pelanggan = st.multiselect(
            "Pelanggan",
            sorted(df["nama_pelanggan"].unique()),
            key="f_pelanggan",
            placeholder="Semua pelanggan",
            on_change=bersihkan_seleksi,
        )
    with c4:
        f_produk = st.multiselect(
            "Kombinasi produk",
            sorted(df["produk_label"].unique()),
            key="f_produk",
            placeholder="Semua produk",
            on_change=bersihkan_seleksi,
        )
    with c5:
        st.button("Reset", on_click=reset_semua, width="stretch",
                  help="Kembalikan semua filter dan seleksi grafik")

    chip_data = []
    if pilih["bulan"]:
        chip_data.append(("Bulan", ", ".join(YM_KE_LABEL[v] for v in pilih["bulan"])))
    if pilih["finishing"]:
        chip_data.append(("Finishing", ", ".join(pilih["finishing"])))
    if pilih["pelanggan"]:
        chip_data.append(("Pelanggan", ", ".join(pilih["pelanggan"])))
    if pilih["produk"]:
        chip_data.append(("Produk", ", ".join(pilih["produk"])))
    if chip_data:
        k_chip, k_btn = st.columns([6, 1.6], vertical_alignment="center")
        with k_chip:
            chips = "".join(
                f'<span class="chip"><b>{html.escape(k)}:</b> {html.escape(v)}</span>' for k, v in chip_data
            )
            st.markdown(f'<span class="chip-label">Seleksi grafik aktif</span>{chips}', unsafe_allow_html=True)
        with k_btn:
            st.button("Hapus seleksi grafik", on_click=bersihkan_seleksi, key="hapus_seleksi", width="stretch")

if isinstance(rentang, (tuple, list)) and len(rentang) == 2:
    tgl_awal, tgl_akhir = rentang
else:
    tgl_awal, tgl_akhir = tgl_min, tgl_max

dff = df[(df["tanggal"].dt.date >= tgl_awal) & (df["tanggal"].dt.date <= tgl_akhir)]
if f_finishing:
    dff = dff[dff["jenis_finishing"].isin(f_finishing)]
if f_pelanggan:
    dff = dff[dff["nama_pelanggan"].isin(f_pelanggan)]
if f_produk:
    dff = dff[dff["produk_label"].isin(f_produk)]


def cross_filter(d, kecuali=""):
    # Terapkan seleksi grafik, kecuali milik grafik itu sendiri
    if pilih["bulan"] and kecuali != "bulan":
        d = d[d["ym"].isin(pilih["bulan"])]
    if pilih["finishing"] and kecuali != "finishing":
        d = d[d["jenis_finishing"].isin(pilih["finishing"])]
    if pilih["pelanggan"] and kecuali != "pelanggan":
        d = d[d["nama_pelanggan"].isin(pilih["pelanggan"])]
    if pilih["produk"] and kecuali != "produk":
        d = d[d["produk_label"].isin(pilih["produk"])]
    return d


if dff.empty:
    st.warning("Tidak ada data untuk kombinasi filter ini. Coba longgarkan filter atau tekan Reset.")
    st.stop()

dfx = cross_filter(dff)
if dfx.empty:
    st.warning("Seleksi grafik tidak menghasilkan data. Tekan 'Hapus seleksi grafik' atau Reset.")
    st.stop()


# ---------------------------------------------------------------------------
# Fungsi tampilan
# ---------------------------------------------------------------------------
def judul_seksi(judul, sub=""):
    st.markdown(
        f'<div class="section-title">{judul}</div><div class="section-sub">{sub}</div>',
        unsafe_allow_html=True,
    )


def judul_kartu(judul, sub=""):
    st.markdown(
        f'<div class="card-title">{judul}</div><div class="card-sub">{sub}</div>',
        unsafe_allow_html=True,
    )


def html_kpi(ikon, judul, nilai, catatan, tooltip, utama=False):
    kelas = "kpi utama" if utama else "kpi"
    return (
        f'<div class="{kelas}" title="{html.escape(tooltip)}">'
        f'<div class="kpi-top"><span class="kpi-label">{html.escape(judul)}</span>'
        f'<span class="kpi-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{IKON[ikon]}</svg></span></div>'
        f'<div class="kpi-value">{html.escape(nilai)}</div>'
        f'<div class="kpi-note">{html.escape(catatan)}</div></div>'
    )


def html_insight(label, nilai, sub):
    return (
        f'<div class="insight"><div class="insight-label">{html.escape(label)}</div>'
        f'<div class="insight-value">{html.escape(nilai)}</div>'
        f'<div class="insight-sub">{html.escape(sub)}</div></div>'
    )


def tata_dasar(fig, tinggi, **kw):
    layout = dict(
        separators=",.",
        height=tinggi,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color="#475569"),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=GARIS, font=dict(color=TEKS, size=12)),
    )
    layout.update(kw)
    fig.update_layout(**layout)
    return fig


GRAFIK_CFG = {"displayModeBar": False}

# ---------------------------------------------------------------------------
# KPI
# ---------------------------------------------------------------------------
total_nilai = dfx["jumlah_rp"].sum()
nilai_tampil = rupiah(total_nilai) if total_nilai < 1_000_000_000 else rupiah_singkat(total_nilai)

kartu = [
    html_kpi("nilai", "Total nilai finishing", nilai_tampil, "Bukan laba atau total pendapatan usaha",
             f"Nilai lengkap: {rupiah(total_nilai)}", utama=True),
    html_kpi("transaksi", "Transaksi unik", angka(dfx["transaksi_id"].nunique()),
             "Kombinasi tanggal dan no. transaksi",
             "Transaksi unik dihitung dari kombinasi tanggal dan nomor transaksi"),
    html_kpi("baris", "Baris pekerjaan", angka(len(dfx)), "Satu baris = satu detail finishing",
             "Satu baris fakta mewakili satu detail pekerjaan finishing"),
    html_kpi("pelanggan", "Pelanggan unik", angka(dfx["pelanggan_key"].nunique()), "Pelanggan berbeda",
             "Jumlah pelanggan berbeda pada data yang tampil"),
    html_kpi("produk", "Kombinasi produk", angka(dfx["produk_key"].nunique()), "Nama + ukuran + halaman",
             "Kombinasi nama produk, ukuran, dan jumlah halaman"),
]
st.markdown('<div class="kpi-grid">' + "".join(kartu) + "</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Donut dan tren bulanan
# ---------------------------------------------------------------------------
st.write("")
kiri, kanan = st.columns([2, 3], gap="medium")

with kiri:
    with st.container(border=True):
        judul_kartu("Komposisi jenis finishing", "Klik segmen untuk memilih jenis finishing")
        d_fin = (
            cross_filter(dff, "finishing")
            .groupby("jenis_finishing", as_index=False)
            .agg(nilai=("jumlah_rp", "sum"), pekerjaan=("finishing_id", "count"))
            .sort_values("nilai", ascending=False)
        )
        st.session_state["urutan_donut"] = list(d_fin["jenis_finishing"])

        donut = go.Figure(
            go.Pie(
                labels=d_fin["jenis_finishing"],
                values=d_fin["nilai"],
                hole=0.6,
                sort=False,
                marker=dict(
                    colors=[WARNA_FIN.get(j, ABU) for j in d_fin["jenis_finishing"]],
                    line=dict(color="#FFFFFF", width=2),
                ),
                pull=[0.07 if j in pilih["finishing"] else 0 for j in d_fin["jenis_finishing"]],
                textinfo="percent",
                textposition="auto",
                insidetextfont=dict(color="#FFFFFF", size=12),
                outsidetextfont=dict(color="#1E293B", size=12),
                customdata=d_fin["pekerjaan"],
                hovertemplate=(
                    "<b>%{label}</b><br>Nilai: Rp%{value:,.0f}"
                    "<br>Kontribusi: %{percent}<br>Jumlah pekerjaan: %{customdata}<extra></extra>"
                ),
            )
        )
        tata_dasar(
            donut,
            390,
            margin=dict(l=10, r=10, t=10, b=0),
            legend=dict(orientation="h", y=-0.04, x=0.5, xanchor="center",
                        font=dict(size=12, color="#475569")),
            annotations=[
                dict(
                    text=f"Total<br><b>{rupiah_singkat(d_fin['nilai'].sum())}</b>",
                    x=0.5, y=0.5, showarrow=False, font=dict(size=14, color=TEKS),
                )
            ],
        )
        st.plotly_chart(donut, key=KEY_DONUT, on_select="rerun", selection_mode="points",
                        width="stretch", config=GRAFIK_CFG)

with kanan:
    with st.container(border=True):
        judul_kartu("Tren bulanan", "Batang: nilai finishing · Garis: transaksi unik · Klik batang untuk memilih bulan")
        d_bln = (
            cross_filter(dff, "bulan")
            .groupby(["ym", "label_bulan"], as_index=False)
            .agg(nilai=("jumlah_rp", "sum"), transaksi=("transaksi_id", "nunique"))
            .sort_values("ym")
        )
        idx_pilih = [i for i, v in enumerate(d_bln["ym"]) if v in pilih["bulan"]] or None
        maks_nilai = float(d_bln["nilai"].max()) if len(d_bln) else 1.0

        tren = make_subplots(specs=[[{"secondary_y": True}]])
        tren.add_trace(
            go.Bar(
                x=d_bln["label_bulan"],
                y=d_bln["nilai"],
                name="Nilai finishing",
                marker_color=BIRU,
                selectedpoints=idx_pilih,
                selected=dict(marker=dict(color=BIRU)),
                unselected=dict(marker=dict(color=BIRU_MUDA)),
                hovertemplate="<b>%{x}</b><br>Nilai: Rp%{y:,.0f}<extra></extra>",
            ),
            secondary_y=False,
        )
        tren.add_trace(
            go.Scatter(
                x=d_bln["label_bulan"],
                y=d_bln["transaksi"],
                name="Transaksi unik",
                mode="lines+markers",
                line=dict(color=ORANYE, width=3),
                marker=dict(size=7, color=ORANYE, line=dict(color="#FFFFFF", width=1.5)),
                hovertemplate="<b>%{x}</b><br>Transaksi unik: %{y}<extra></extra>",
            ),
            secondary_y=True,
        )
        tren.update_yaxes(title_text="Nilai finishing (Rp)", secondary_y=False, gridcolor=GARIS,
                          zeroline=False, rangemode="tozero", **sumbu_rupiah(maks_nilai))
        tren.update_yaxes(title_text="Transaksi unik", secondary_y=True, showgrid=False,
                          zeroline=False, rangemode="tozero")
        tren.update_xaxes(categoryorder="array", categoryarray=list(d_bln["label_bulan"]),
                          showgrid=False, linecolor=GARIS)
        tata_dasar(
            tren,
            390,
            legend=dict(orientation="h", y=1.1, x=0, font=dict(size=12)),
            hovermode="x unified",
            bargap=0.35,
        )
        st.plotly_chart(tren, key=KEY_BULAN, on_select="rerun", selection_mode="points",
                        width="stretch", config=GRAFIK_CFG)

# ---------------------------------------------------------------------------
# Ranking
# ---------------------------------------------------------------------------
judul_seksi("Analisis ranking", "Klik batang untuk memilih; seleksi akan memengaruhi KPI dan grafik lain")


def ranking(d, kolom):
    total = d["jumlah_rp"].sum()
    r = (
        d.groupby(kolom, as_index=False)
        .agg(
            nilai=("jumlah_rp", "sum"),
            pekerjaan=("finishing_id", "count"),
            transaksi=("transaksi_id", "nunique"),
        )
        .sort_values("nilai", ascending=False)
        .reset_index(drop=True)
    )
    r["kontribusi"] = r["nilai"] / total * 100 if total else 0
    r.insert(0, "peringkat", range(1, len(r) + 1))
    return r


def bar_horizontal(r, kolom, terpilih, maks_label=34):
    r = r.iloc[::-1]
    penuh = list(r[kolom])
    pendek = [pendekkan(v, maks_label) for v in penuh]
    idx = [i for i, v in enumerate(penuh) if v in terpilih] or None
    maks = float(r["nilai"].max()) if len(r) else 1.0
    fig = go.Figure(
        go.Bar(
            x=r["nilai"],
            y=penuh,
            orientation="h",
            marker_color=BIRU,
            selectedpoints=idx,
            selected=dict(marker=dict(color=ORANYE)),
            unselected=dict(marker=dict(color=ABU)),
            text=[rupiah_singkat(v) for v in r["nilai"]],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(size=11, color=TEKS2),
            customdata=r[["pekerjaan", "transaksi", "kontribusi"]],
            hovertemplate=(
                "<b>%{y}</b><br>Nilai: Rp%{x:,.0f}"
                "<br>Jumlah pekerjaan: %{customdata[0]}"
                "<br>Jumlah transaksi: %{customdata[1]}"
                "<br>Kontribusi: %{customdata[2]:.1f}%<extra></extra>"
            ),
        )
    )
    tata_dasar(fig, max(340, 36 * len(r) + 60), margin=dict(l=0, r=10, t=10, b=0), bargap=0.3)
    fig.update_xaxes(range=[0, maks * 1.35], gridcolor=GARIS, zeroline=False, title=None, **sumbu_rupiah(maks))
    fig.update_yaxes(tickmode="array", tickvals=penuh, ticktext=pendek, automargin=True, title=None)
    return fig


def tabel_html(r, kolom, judul):
    baris = []
    for _, x in r.iterrows():
        baris.append(
            "<tr>"
            f'<td class="c">{int(x["peringkat"])}</td>'
            f'<td class="nm">{html.escape(str(x[kolom]))}</td>'
            f'<td class="n">{rupiah(x["nilai"])}</td>'
            f'<td class="n">{angka(x["pekerjaan"])}</td>'
            f'<td class="n">{angka(x["transaksi"])}</td>'
            f'<td class="n">{persen(x["kontribusi"])}</td>'
            "</tr>"
        )
    kepala = (
        "<tr>"
        '<th class="c">Peringkat</th>'
        f"<th>{html.escape(judul)}</th>"
        '<th class="n">Nilai finishing</th>'
        '<th class="n">Pekerjaan</th>'
        '<th class="n">Transaksi</th>'
        '<th class="n">Kontribusi</th>'
        "</tr>"
    )
    return (
        '<div class="tbl-wrap"><table class="tbl"><thead>'
        + kepala
        + "</thead><tbody>"
        + "".join(baris)
        + "</tbody></table></div>"
    )


def panel_ranking(r, kolom, key, terpilih, judul_chart, judul_kolom, maks_label):
    a, b = st.columns([3, 2], gap="large")
    with a:
        st.markdown(f'<div class="mini-title">{judul_chart}</div>', unsafe_allow_html=True)
        st.plotly_chart(
            bar_horizontal(r.head(10), kolom, terpilih, maks_label),
            key=key, on_select="rerun", selection_mode="points",
            width="stretch", config=GRAFIK_CFG,
        )
    with b:
        st.markdown('<div class="mini-title">Tabel pendukung (urut nilai finishing)</div>',
                    unsafe_allow_html=True)
        st.markdown(tabel_html(r, kolom, judul_kolom), unsafe_allow_html=True)


with st.container(border=True):
    tab_pel, tab_prod, tab_fin = st.tabs(["Top 10 Pelanggan", "Top 10 Kombinasi Produk", "Ranking Jenis Finishing"])
    with tab_pel:
        panel_ranking(ranking(cross_filter(dff, "pelanggan"), "nama_pelanggan"), "nama_pelanggan",
                      KEY_PEL, pilih["pelanggan"], "Top 10 pelanggan berdasarkan nilai finishing",
                      "Pelanggan", 28)
    with tab_prod:
        panel_ranking(ranking(cross_filter(dff, "produk"), "produk_label"), "produk_label",
                      KEY_PROD, pilih["produk"], "Top 10 kombinasi produk berdasarkan nilai finishing",
                      "Kombinasi produk", 32)
    with tab_fin:
        panel_ranking(ranking(cross_filter(dff, "finishing"), "jenis_finishing"), "jenis_finishing",
                      KEY_FIN, pilih["finishing"], "Ranking jenis finishing berdasarkan nilai",
                      "Jenis finishing", 28)

# ---------------------------------------------------------------------------
# Insight manajerial (dihitung dari data aktif)
# ---------------------------------------------------------------------------
judul_seksi("Insight manajerial", "Dihitung otomatis dari data yang sedang tampil sesuai filter dan seleksi")

per_bulan = dfx.groupby("label_bulan")["jumlah_rp"].sum()
per_fin = dfx.groupby("jenis_finishing")["jumlah_rp"].sum()
per_pel = dfx.groupby("nama_pelanggan")["jumlah_rp"].sum()

insight = [
    html_insight("Bulan dengan nilai finishing tertinggi", per_bulan.idxmax(), rupiah(per_bulan.max())),
    html_insight("Jenis finishing dengan kontribusi terbesar", per_fin.idxmax(),
                 f"{rupiah(per_fin.max())} ({persen(per_fin.max() / total_nilai * 100)})"),
    html_insight("Pelanggan dengan kontribusi terbesar", per_pel.idxmax(),
                 f"{rupiah(per_pel.max())} ({persen(per_pel.max() / total_nilai * 100)})"),
    html_insight("Rata-rata nilai per baris pekerjaan", rupiah(total_nilai / len(dfx)),
                 f"dari {angka(len(dfx))} baris pekerjaan"),
]
st.markdown('<div class="insight-grid">' + "".join(insight) + "</div>", unsafe_allow_html=True)

catatan = f"Insight dihitung dari {angka(len(dfx))} baris pekerjaan pada {dfx['ym'].nunique()} bulan data."
if df["ym"].nunique() < 12:
    catatan += " Data belum mencakup satu tahun penuh, sehingga pola bulanan belum dapat dianggap pola musiman."
st.caption(catatan)

# ---------------------------------------------------------------------------
# Rincian pekerjaan finishing
# ---------------------------------------------------------------------------
judul_seksi("Rincian pekerjaan finishing",
            "Cari dengan kotak pencarian, urutkan dengan klik judul kolom, dan unduh dalam format CSV")

rincian = dfx[
    [
        "tanggal", "no_transaksi", "nama_pelanggan", "produk_label",
        "jenis_finishing", "detail_finishing", "jumlah_unit",
        "satuan_unit", "banyaknya_pcs", "jumlah_rp",
    ]
].sort_values(["tanggal", "no_transaksi"])

with st.container(border=True):
    cari = st.text_input(
        "Cari (no. transaksi, pelanggan, produk, jenis atau detail finishing)",
        placeholder="Ketik kata kunci...",
    )

    if cari.strip():
        teks = (
            rincian[["no_transaksi", "nama_pelanggan", "produk_label", "jenis_finishing", "detail_finishing"]]
            .astype(str)
            .agg(" ".join, axis=1)
            .str.lower()
        )
        rincian = rincian[teks.str.contains(cari.strip().lower(), regex=False)]

    st.dataframe(
        rincian,
        hide_index=True,
        width="stretch",
        height=420,
        column_config={
            "tanggal": st.column_config.DateColumn("Tanggal", format="DD-MM-YYYY"),
            "no_transaksi": "No. transaksi",
            "nama_pelanggan": "Pelanggan",
            "produk_label": "Produk",
            "jenis_finishing": "Jenis",
            "detail_finishing": "Detail finishing",
            "jumlah_unit": st.column_config.NumberColumn("Unit", format="%.2f"),
            "satuan_unit": "Satuan",
            "banyaknya_pcs": st.column_config.NumberColumn("Pcs"),
            "jumlah_rp": st.column_config.NumberColumn("Nilai (Rp)", format="localized"),
        },
    )

    unduh = rincian.copy()
    unduh["tanggal"] = unduh["tanggal"].dt.strftime("%d-%m-%Y")
    unduh = unduh.rename(
        columns={
            "tanggal": "Tanggal",
            "no_transaksi": "No. transaksi",
            "nama_pelanggan": "Pelanggan",
            "produk_label": "Produk",
            "jenis_finishing": "Jenis finishing",
            "detail_finishing": "Detail finishing",
            "jumlah_unit": "Jumlah unit",
            "satuan_unit": "Satuan",
            "banyaknya_pcs": "Pcs",
            "jumlah_rp": "Nilai (Rp)",
        }
    )

    b1, b2 = st.columns([4, 1.3], vertical_alignment="center")
    with b1:
        st.caption(f"{angka(len(rincian))} baris ditampilkan.")
    with b2:
        st.download_button(
            "Unduh rincian (CSV)",
            unduh.to_csv(index=False).encode("utf-8-sig"),
            file_name="rincian_finishing.csv",
            mime="text/csv",
            width="stretch",
        )

st.caption("Sumber data: Data Warehouse printing_dw (fact_finishing dan empat tabel dimensi).")
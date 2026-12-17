import sys
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from decimal import Decimal
from db_connection import engine
from hitung_tarif import hitung_tarif
from ui_shared import render_header, render_navigasi, terapkan_tema
from etl_pipeline import jalankan_etl

# Konfigurasi halaman
st.set_page_config(
    page_title="Input Transaksi",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="collapsed",
)

terapkan_tema()
render_navigasi()

# Inisialisasi session state
if "detail_transaksi" not in st.session_state:
    st.session_state.detail_transaksi = []

if "minta_ubah_identitas" not in st.session_state:
    st.session_state.minta_ubah_identitas = False

if "transaksi_aktif" not in st.session_state:
    st.session_state.transaksi_aktif = None



# Gaya tampilan
st.markdown("""
<style>
.block-container {max-width:1200px;}
.langkah {display:flex; align-items:center; gap:0.6rem; margin:0.1rem 0 0.8rem 0;}
.langkah .nomor {background:linear-gradient(135deg,#2563EB 0%,#60A5FA 100%); color:#FFFFFF;
    width:1.7rem; height:1.7rem; border-radius:50%; display:flex; align-items:center;
    justify-content:center; font-weight:700; font-size:0.9rem;}
.langkah .teks {font-size:1.1rem; font-weight:700; color:#1E293B;}
.sub-grup {font-size:0.74rem; font-weight:700; color:#64748B; text-transform:uppercase;
    letter-spacing:0.05em; margin:0.2rem 0 0.4rem 0;}
.badge-estimasi {display:inline-block; background:#FEF3C7; color:#B45309; padding:0.15rem 0.6rem;
    border-radius:999px; font-size:0.78rem; font-weight:600;}
.ringkas {display:grid; grid-template-columns:minmax(0,1fr) minmax(220px,300px); gap:0.75rem;
    margin-bottom:0.9rem;}
.ringkas-info {display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:0.75rem;
    background:#F8FAFC; border:1px solid #E2E8F0; border-radius:12px; padding:0.85rem 1rem;
    align-content:center;}
.ringkas-info span {display:block; font-size:0.72rem; font-weight:600; color:#64748B;
    text-transform:uppercase; letter-spacing:0.04em;}
.ringkas-info b {font-size:0.95rem; color:#1E293B; overflow-wrap:anywhere;}
.ringkas-total {background:linear-gradient(135deg,#FFFFFF 0%,#EFF6FF 100%); border:1px solid #E2E8F0;
    border-top:3px solid #2563EB; border-radius:12px; padding:0.85rem 1.1rem;}
.ringkas-total span {display:block; font-size:0.78rem; font-weight:600; color:#64748B;}
.ringkas-total b {display:block; font-size:clamp(1.3rem, 2vw, 1.7rem); color:#1D4ED8;
    margin-top:0.2rem; line-height:1.2;}
@media (max-width: 900px) {
    .ringkas {grid-template-columns:1fr;}
    .ringkas-info {grid-template-columns:repeat(2,minmax(0,1fr));}
}
</style>
""", unsafe_allow_html=True)


# Fungsi data master
@st.cache_data(ttl=60)
def ambil_data_master():
    pelanggan = pd.read_sql("""
        SELECT pelanggan_id, nama_pelanggan
        FROM printing_ops.pelanggan
        ORDER BY nama_pelanggan
    """, engine)

    produk = pd.read_sql("""
        SELECT produk_id, nama_produk, ukuran, halaman
        FROM printing_ops.produk
        ORDER BY nama_produk, ukuran, halaman
    """, engine)

    finishing = pd.read_sql("""
        SELECT finishing_id, jenis_finishing,
               detail_finishing, satuan_unit
        FROM printing_ops.finishing
        ORDER BY jenis_finishing, detail_finishing
    """, engine)

    return pelanggan, produk, finishing


def ambil_jumlah_unit(detail, satuan):
    """Membaca jumlah unit dari detail finishing."""

    pola = {
        "lipatan": r"\((\d+)\s*lipatan\)",
        "garis creasing": r"Creasing\s+(\d+)\s+garis",
        "katern": r"(\d+)\s*katern",
        "titik kawat": r"(\d+)\s*titik",
        "cm tebal punggung": r"(\d+(?:[.,]\d+)?)\s*cm",
        "potongan": r"\((\d+)\s*potongan\)",
        "pcs": None
    }

    if satuan == "pcs":
        return 1

    regex = pola.get(satuan)

    if regex:
        hasil = re.search(regex, detail, re.IGNORECASE)
        if hasil:
            return float(hasil.group(1).replace(",", "."))

    raise ValueError(
        f"Jumlah unit tidak dapat dibaca dari detail: {detail}"
    )


# Fungsi bantu
def format_rupiah(nilai):
    return "Rp{:,.0f}".format(nilai).replace(",", ".")


def rapikan(nilai):
    """Tampilkan '-' untuk nilai kosong dan hilangkan '.0' pada angka."""
    if nilai is None or pd.isna(nilai) or nilai == "":
        return "-"
    if isinstance(nilai, float) and nilai.is_integer():
        return str(int(nilai))
    return str(nilai)


def judul_langkah(nomor, teks):
    st.markdown(
        f'<div class="langkah"><div class="nomor">{nomor}</div>'
        f'<div class="teks">{teks}</div></div>',
        unsafe_allow_html=True
    )


# Validasi transaksi
def nomor_sudah_dipakai(no_transaksi, tanggal):
    """Mengembalikan True, False, atau None jika pemeriksaan gagal."""

    try:
        with engine.connect() as conn:
            baris = conn.execute(
                text("""
                    SELECT 1
                    FROM printing_ops.transaksi
                    WHERE tanggal = :tanggal
                      AND no_transaksi = :no
                    LIMIT 1
                """),
                {
                    "tanggal": tanggal,
                    "no": no_transaksi
                }
            ).first()

        return baris is not None

    except Exception as e:
        st.error(f"Gagal memeriksa nomor transaksi: {e}")
        return None


def validasi_identitas(
    no_transaksi,
    tanggal,
    nama_pelanggan,
    nomor_dipakai,
    pemeriksaan_gagal=False
):
    masalah = []

    if not no_transaksi:
        masalah.append("Nomor transaksi belum diisi.")

    if tanggal is None:
        masalah.append("Tanggal transaksi belum diisi.")

    if not nama_pelanggan:
        masalah.append("Pelanggan belum dipilih atau diisi.")

    if nomor_dipakai:
        masalah.append(
            "Nomor transaksi sudah digunakan pada tanggal tersebut."
        )

    if pemeriksaan_gagal:
        masalah.append(
            "Pemeriksaan nomor transaksi gagal. "
            "Periksa koneksi database sebelum melanjutkan."
        )

    return masalah

def simpan_transaksi(transaksi, daftar_detail):
    """Menyimpan transaksi dan seluruh detail secara atomik."""

    with engine.begin() as conn:

        # Validasi ulang nomor transaksi
        duplikat = conn.execute(
            text("""
                SELECT 1
                FROM printing_ops.transaksi
                WHERE tanggal = :tanggal
                  AND no_transaksi = :no
                LIMIT 1
            """),
            {
                "tanggal": transaksi["tanggal"],
                "no": transaksi["no_transaksi"]
            }
        ).first()

        if duplikat:
            raise ValueError(
                "Nomor transaksi sudah digunakan pada tanggal tersebut."
            )

        # Cari pelanggan yang sudah terdaftar
        pelanggan_id = conn.execute(
            text("""
                SELECT pelanggan_id
                FROM printing_ops.pelanggan
                WHERE nama_pelanggan = :nama
                LIMIT 1
            """),
            {"nama": transaksi["nama_pelanggan"].strip()}
        ).scalar_one_or_none()

        # Buat pelanggan baru jika belum terdaftar
        if pelanggan_id is None:
            hasil_pelanggan = conn.execute(
                text("""
                    INSERT INTO printing_ops.pelanggan
                    (nama_pelanggan)
                    VALUES (:nama)
                """),
                {"nama": transaksi["nama_pelanggan"].strip()}
            )

            pelanggan_id = hasil_pelanggan.lastrowid

        # Simpan transaksi utama
        hasil_transaksi = conn.execute(
            text("""
                INSERT INTO printing_ops.transaksi
                (no_transaksi, tanggal, pelanggan_id)
                VALUES (:no, :tanggal, :pelanggan_id)
            """),
            {
                "no": transaksi["no_transaksi"],
                "tanggal": transaksi["tanggal"],
                "pelanggan_id": pelanggan_id
            }
        )

        transaksi_id = hasil_transaksi.lastrowid
        
        # Simpan seluruh detail pekerjaan
        for item in daftar_detail:
            conn.execute(
                text("""
                    INSERT INTO printing_ops.transaksi_detail (
                        transaksi_id,
                        produk_id,
                        finishing_id,
                        jumlah_unit,
                        banyaknya_pcs,
                        tarif_per_unit,
                        harga_satuan,
                        biaya_minimum,
                        jumlah_rp
                    )
                    VALUES (
                        :transaksi_id,
                        :produk_id,
                        :finishing_id,
                        :jumlah_unit,
                        :banyaknya_pcs,
                        :tarif_per_unit,
                        :harga_satuan,
                        :biaya_minimum,
                        :jumlah_rp
                    )
                """),
                {
                    "transaksi_id": transaksi_id,
                    "produk_id": item["produk_id"],
                    "finishing_id": item["finishing_id"],
                    "jumlah_unit": Decimal(str(item["jumlah_unit"])),
                    "banyaknya_pcs": item["banyaknya_pcs"],
                    "tarif_per_unit": Decimal(str(item["tarif_per_unit"])),
                    "harga_satuan": Decimal(str(item["harga_satuan"])),
                    "biaya_minimum": Decimal(str(item["biaya_minimum"])),
                    "jumlah_rp": Decimal(str(item["jumlah_rp"]))
                }
            )

    return transaksi_id

try:
    pelanggan, produk, finishing = ambil_data_master()

    jumlah_detail = len(st.session_state.detail_transaksi)
    terkunci = jumlah_detail > 0

    if not terkunci:
        st.session_state.minta_ubah_identitas = False
    
    render_header(
        "Input Transaksi",
        "Pencatatan transaksi dan detail pekerjaan percetakan",
        [
            ("Pelanggan", f"{len(pelanggan)}"),
            ("Produk", f"{len(produk)}"),
            ("Detail finishing", f"{len(finishing)}"),
        ],
    )

    pesan_simpan = st.session_state.pop(
        "pesan_sukses_simpan",
        None
    )

    if pesan_simpan:
        st.success(pesan_simpan)

    pesan_etl = st.session_state.pop(
        "pesan_etl",
        None
    )

    pesan_etl_error = st.session_state.pop(
        "pesan_etl_error",
        None
    )

    if pesan_etl:
        st.success(pesan_etl)

    if pesan_etl_error:
        st.warning(pesan_etl_error)


    # Informasi transaksi
    with st.container(border=True):
        judul_langkah(1, "Informasi Transaksi")

        col1, col2 = st.columns(2)

        with col1:
            no_transaksi = st.text_input(
                "Nomor Transaksi",
                placeholder="Masukkan nomor transaksi",
                disabled=terkunci,
                key="no_transaksi_input"
            ).strip()

        with col2:
            tanggal = st.date_input(
                "Tanggal Transaksi",
                disabled=terkunci,
                key="tanggal_input"
            )

        mode_pelanggan = st.radio(
            "Pelanggan",
            options=["Pelanggan lama", "Pelanggan baru"],
            horizontal=True,
            disabled=terkunci,
            key="mode_pelanggan"
        )

        if mode_pelanggan == "Pelanggan lama":
            nama_pelanggan_final = st.selectbox(
                "Pilih pelanggan",
                options=pelanggan["nama_pelanggan"].tolist(),
                index=None,
                placeholder="Cari atau ketik nama pelanggan...",
                disabled=terkunci,
                key="pelanggan_lama_input"
            )
        else:
            nama_baru = st.text_input(
                "Nama pelanggan baru",
                placeholder="Contoh: PT Pelanggan Baru",
                disabled=terkunci,
                key="pelanggan_baru_input"
            ).strip()

            if nama_baru and not terkunci:
                nama_terdaftar = (
                    pelanggan["nama_pelanggan"].str.lower().tolist()
                )

                if nama_baru.lower() in nama_terdaftar:
                    st.warning(
                        "Nama ini sudah terdaftar. Sistem akan memakai "
                        "data pelanggan yang sudah ada, bukan membuat duplikat."
                    )
                else:
                    st.caption(
                        "Pelanggan baru akan dibuat saat transaksi disimpan."
                    )

            nama_pelanggan_final = nama_baru or None

        # Pulihkan identitas transaksi jika detail sudah ada
        if terkunci and st.session_state.transaksi_aktif is None:
            nama_normal = (
                str(nama_pelanggan_final).strip().lower()
                if nama_pelanggan_final
                else ""
            )

            pelanggan_cocok = pelanggan[
                pelanggan["nama_pelanggan"]
                .astype(str)
                .str.strip()
                .str.lower() == nama_normal
            ]

            pelanggan_id = (
                int(pelanggan_cocok.iloc[0]["pelanggan_id"])
                if not pelanggan_cocok.empty
                else None
            )

            st.session_state.transaksi_aktif = {
                "no_transaksi": no_transaksi,
                "tanggal": tanggal,
                "pelanggan_id": pelanggan_id,
                "nama_pelanggan": nama_pelanggan_final,
                "mode_pelanggan": mode_pelanggan
            }

        # Pemeriksaan nomor transaksi
        nomor_dipakai = False
        pemeriksaan_nomor_gagal = False

        if not terkunci and no_transaksi and tanggal:
            nomor_dipakai = nomor_sudah_dipakai(
                no_transaksi,
                tanggal
            )

            if nomor_dipakai is None:
                pemeriksaan_nomor_gagal = True

            elif nomor_dipakai:
                st.error(
                    f"Nomor {no_transaksi} sudah digunakan pada "
                    f"{tanggal:%d-%m-%Y}. Gunakan nomor lain."
                )

        masalah_identitas = validasi_identitas(
            no_transaksi,
            tanggal,
            nama_pelanggan_final,
            nomor_dipakai,
            pemeriksaan_nomor_gagal
        )

        # Penguncian identitas
        if terkunci:
            st.caption(
                "Identitas transaksi terkunci karena sudah ada "
                f"{jumlah_detail} detail pekerjaan."
            )

            if not st.session_state.minta_ubah_identitas:
                if st.button("Ubah Identitas Transaksi"):
                    st.session_state.minta_ubah_identitas = True
                    st.rerun()

            else:
                st.warning(
                    f"Mengubah identitas akan menghapus {jumlah_detail} "
                    "detail pekerjaan yang belum disimpan. "
                    "Lanjutkan?"
                )

                b1, b2 = st.columns(2)

                with b1:
                    if st.button(
                        "Ya, hapus detail dan ubah identitas",
                        type="primary",
                        width="stretch"
                    ):
                        st.session_state.detail_transaksi = []
                        st.session_state.transaksi_aktif = None
                        st.session_state.minta_ubah_identitas = False
                        st.rerun()

                with b2:
                    if st.button("Batal", width="stretch"):
                        st.session_state.minta_ubah_identitas = False
                        st.rerun()

    # Status kelengkapan identitas
    identitas_siap = (
        not st.session_state.minta_ubah_identitas
        and (
            terkunci
            or not masalah_identitas
        )
    )

    # Detail pekerjaan
    with st.container(border=True):
        judul_langkah(2, "Tambah Detail Pekerjaan")

        kiri, kanan = st.columns([3, 2], gap="large")

        with kiri:
            produk_id = st.selectbox(
                "Produk",
                options=produk["produk_id"].tolist(),
                format_func=lambda x: (
                    lambda p: (
                        f"{p['nama_produk']} | {rapikan(p['ukuran'])} | "
                        f"{rapikan(p['halaman'])} halaman"
                    )
                )(produk.loc[produk["produk_id"] == x].iloc[0]),
                key="produk_input"
            )

            c1, c2 = st.columns(2)

            with c1:
                jenis_finishing = st.selectbox(
                    "Jenis Finishing",
                    options=sorted(
                        finishing["jenis_finishing"].unique().tolist()
                    ),
                    key="jenis_finishing_input"
                )

            pilihan_finishing = finishing[
                finishing["jenis_finishing"] == jenis_finishing
            ].copy().sort_values("detail_finishing")

            with c2:
                finishing_id = st.selectbox(
                    "Detail Finishing",
                    options=pilihan_finishing["finishing_id"].tolist(),
                    format_func=lambda x: pilihan_finishing.loc[
                        pilihan_finishing["finishing_id"] == x,
                        "detail_finishing"
                    ].iloc[0],
                    key=f"detail_finishing_{jenis_finishing}"
                )

            detail_dipilih = pilihan_finishing[
                pilihan_finishing["finishing_id"] == finishing_id
            ].iloc[0]

            jumlah_unit = ambil_jumlah_unit(
                detail_dipilih["detail_finishing"],
                detail_dipilih["satuan_unit"]
            )

            c3, c4 = st.columns(2)

            with c3:
                st.text_input(
                    "Jumlah Unit (otomatis)",
                    value=f"{jumlah_unit:g} {detail_dipilih['satuan_unit']}",
                    disabled=True,
                    key=f"unit_{finishing_id}"
                )

            with c4:
                banyaknya_pcs = st.number_input(
                    "Banyaknya Pcs",
                    min_value=1,
                    step=1,
                    value=100,
                    key="banyaknya_pcs_input"
                )

        hasil = None
        galat_hitung = None

        try:
            hasil = hitung_tarif(
                jenis_finishing=jenis_finishing,
                jumlah_unit=jumlah_unit,
                banyaknya_pcs=banyaknya_pcs
            )
        except Exception as e:
            galat_hitung = str(e)

        with kanan:
            with st.container(border=True):
                st.markdown("**Perhitungan Otomatis**")

                if hasil is not None:
                    m1, m2 = st.columns(2)
                    m1.metric(
                        "Tarif per Unit",
                        format_rupiah(hasil["tarif_per_unit"])
                    )
                    m2.metric(
                        "Harga Satuan",
                        format_rupiah(hasil["harga_satuan"])
                    )

                    m3, m4 = st.columns(2)
                    m3.metric(
                        "Biaya Minimum",
                        format_rupiah(hasil["biaya_minimum"])
                    )
                    m4.metric(
                        "Jumlah Akhir",
                        format_rupiah(hasil["jumlah_rp"])
                    )

                    status = hasil.get("status_tarif")
                    if status:
                        st.markdown(
                            f'<span class="badge-estimasi">Tarif: {status}</span>',
                            unsafe_allow_html=True
                        )
                else:
                    st.error(f"Gagal menghitung tarif: {galat_hitung}")

        if not identitas_siap:
            st.warning(
                "Lengkapi informasi transaksi terlebih dahulu: "
                + " ".join(masalah_identitas)
            )

        tambah_detail = st.button(
            "+ Tambah Detail",
            type="primary",
            width="stretch",
            disabled=(hasil is None or not identitas_siap)
        )

        if tambah_detail and hasil is not None and identitas_siap:
            produk_dipilih = produk[
                produk["produk_id"] == produk_id
            ].iloc[0]

            # Simpan identitas saat detail pertama ditambahkan
            if not st.session_state.detail_transaksi:
                nama_normal = (
                    str(nama_pelanggan_final).strip().lower()
                )

                pelanggan_cocok = pelanggan[
                    pelanggan["nama_pelanggan"]
                    .astype(str)
                    .str.strip()
                    .str.lower() == nama_normal
                ]

                pelanggan_id = (
                    int(pelanggan_cocok.iloc[0]["pelanggan_id"])
                    if not pelanggan_cocok.empty
                    else None
                )

                st.session_state.transaksi_aktif = {
                    "no_transaksi": no_transaksi,
                    "tanggal": tanggal,
                    "pelanggan_id": pelanggan_id,
                    "nama_pelanggan": nama_pelanggan_final,
                    "mode_pelanggan": mode_pelanggan
                }

            st.session_state.detail_transaksi.append({
                "produk_id": int(produk_id),
                "produk": produk_dipilih["nama_produk"],
                "ukuran": produk_dipilih["ukuran"],
                "halaman": produk_dipilih["halaman"],
                "finishing_id": int(finishing_id),
                "jenis_finishing": jenis_finishing,
                "detail_finishing": detail_dipilih["detail_finishing"],
                "jumlah_unit": jumlah_unit,
                "banyaknya_pcs": int(banyaknya_pcs),
                "tarif_per_unit": hasil["tarif_per_unit"],
                "harga_satuan": hasil["harga_satuan"],
                "biaya_minimum": hasil["biaya_minimum"],
                "jumlah_rp": hasil["jumlah_rp"]
            })

            st.session_state.pesan_sukses = (
                "Detail pekerjaan berhasil ditambahkan."
            )
            st.rerun()

        pesan_sukses = st.session_state.pop("pesan_sukses", None)
        if pesan_sukses:
            st.success(pesan_sukses)

    # Ringkasan transaksi
    with st.container(border=True):
        judul_langkah(3, "Ringkasan Transaksi")

        daftar_detail = st.session_state.detail_transaksi

        if daftar_detail:
            total = sum(item["jumlah_rp"] for item in daftar_detail)

            transaksi_aktif = st.session_state.transaksi_aktif or {}

            no_ringkasan = transaksi_aktif.get(
                "no_transaksi",
                no_transaksi or "-"
            )

            pelanggan_ringkasan = transaksi_aktif.get(
                "nama_pelanggan",
                nama_pelanggan_final or "-"
            )

            tanggal_ringkasan = transaksi_aktif.get(
                "tanggal",
                tanggal
            )

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("No. Transaksi", no_ringkasan)
            k2.metric("Pelanggan", pelanggan_ringkasan)
            k3.metric("Jumlah Detail", len(daftar_detail))
            k4.metric("Total Nilai Transaksi", format_rupiah(total))

            if tanggal_ringkasan:
                st.caption(
                    f"Tanggal transaksi: {tanggal_ringkasan:%d-%m-%Y}"
                )

            tabel = pd.DataFrame(daftar_detail)

            tampilkan = pd.DataFrame({
                "No": range(1, len(tabel) + 1),
                "Produk": tabel["produk"],
                "Ukuran": tabel["ukuran"].map(rapikan),
                "Halaman": tabel["halaman"].map(rapikan),
                "Jenis Finishing": tabel["jenis_finishing"],
                "Detail Finishing": tabel["detail_finishing"],
                "Jumlah Unit": tabel["jumlah_unit"].map(lambda v: f"{v:g}"),
                "Jumlah Pcs": tabel["banyaknya_pcs"],
                "Tarif/Unit": tabel["tarif_per_unit"].map(format_rupiah),
                "Harga Satuan": tabel["harga_satuan"].map(format_rupiah),
                "Jumlah (Rp)": tabel["jumlah_rp"].map(format_rupiah),
            })

            st.dataframe(
                tampilkan,
                width="stretch",
                hide_index=True
            )

            h1, h2 = st.columns([4, 1], vertical_alignment="bottom")

            with h1:
                pilihan_hapus = st.selectbox(
                    "Pilih detail untuk dihapus",
                    options=list(range(len(daftar_detail))),
                    format_func=lambda x: (
                        f"Detail {x + 1} - "
                        f"{daftar_detail[x]['jenis_finishing']} - "
                        f"{daftar_detail[x]['detail_finishing']}"
                    ),
                    key="pilihan_hapus"
                )

            with h2:
                if st.button("Hapus Detail", width="stretch"):
                    st.session_state.detail_transaksi.pop(pilihan_hapus)

                    if not st.session_state.detail_transaksi:
                        st.session_state.transaksi_aktif = None
                        st.session_state.minta_ubah_identitas = False

                    st.rerun()

        else:
            st.info("Belum ada detail pekerjaan yang ditambahkan.")

        masalah_simpan = list(masalah_identitas) if not terkunci else []

        transaksi_aktif = st.session_state.transaksi_aktif or {}
        
        masalah_simpan = []
        
        if not daftar_detail:
            masalah_simpan.append(
                "Minimal satu detail pekerjaan diperlukan."
            )
            
        if daftar_detail and not transaksi_aktif:
            masalah_simpan.append(
                "Identitas transaksi tidak ditemukan."
            )
                
        if daftar_detail and transaksi_aktif:
            if not transaksi_aktif.get("no_transaksi"):
                masalah_simpan.append("Nomor transaksi belum tersedia.")

            if not transaksi_aktif.get("tanggal"):
                masalah_simpan.append("Tanggal transaksi belum tersedia.")

            if not transaksi_aktif.get("nama_pelanggan"):
                masalah_simpan.append("Pelanggan belum tersedia.")

        if masalah_simpan:
            st.caption(
                "Belum dapat disimpan: " + " ".join(masalah_simpan)
            )

        if st.button(
            "Simpan Transaksi",
            type="primary",
            width="stretch",
            disabled=bool(masalah_simpan)
        ):
            try:
                # 1. Simpan transaksi ke database operasional
                transaksi_id = simpan_transaksi(
                    transaksi_aktif,
                    daftar_detail
                )

                # 2. Simpan pesan keberhasilan transaksi
                st.session_state.pesan_sukses_simpan = (
                    f"Transaksi berhasil disimpan. ID transaksi: {transaksi_id}"
                )

                # 3. Jalankan ETL setelah transaksi berhasil disimpan
                try:
                    with st.spinner(
                        "Transaksi tersimpan. Sedang memperbarui Data Warehouse..."
                    ):
                        hasil_etl = jalankan_etl()

                    st.session_state.pesan_etl = (
                        "ETL berhasil. Data Warehouse telah diperbarui. "
                        f"Jumlah baris: {hasil_etl['jumlah_baris']:,}."
                    )

                except Exception as e:
                    st.session_state.pesan_etl_error = (
                        "Transaksi berhasil disimpan, tetapi ETL gagal. "
                        "Data Warehouse belum dipastikan diperbarui. "
                        f"Detail error: {e}"
                    )

                # 4. Bersihkan form setelah transaksi tersimpan
                st.session_state.detail_transaksi = []
                st.session_state.transaksi_aktif = None
                st.session_state.minta_ubah_identitas = False

                # 5. Bersihkan cache dan muat ulang halaman
                st.cache_data.clear()
                st.rerun()

            except ValueError as e:
                st.error(str(e))

            except IntegrityError:
                st.error(
                    "Penyimpanan gagal karena terjadi konflik data "
                    "atau pelanggaran aturan database. Tidak ada data "
                    "yang disimpan."
                )

            except Exception as e:
                st.error(
                    f"Penyimpanan transaksi gagal. "
                    f"Detail: {e}"
                )

except Exception as e:
    st.error(f"Terjadi kesalahan: {e}")
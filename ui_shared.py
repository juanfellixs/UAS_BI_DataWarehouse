"""Tema visual bersama: Modern Corporate White + Soft Blue Gradient.

Hanya berisi tampilan (CSS dan kerangka header/navigasi).
Tidak ada query, perhitungan, atau logika bisnis di file ini.
"""
import html

import streamlit as st

_IKON_CETAK = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M6 9V3h12v6M6 18H4v-7h16v7h-2M6 14h12v7H6z"/></svg>'
)

_CSS = """
<style>
/* Dasar: putih, tema terang */
:root {color-scheme: light;}
.stApp {background:#FFFFFF;}
.stApp :where(p, label, li, h1, h2, h3, h4) {color:#1E293B;}
header[data-testid="stHeader"] {background:transparent;}
.block-container {padding-top:1.2rem; padding-bottom:3rem;}

/* Sidebar bawaan disembunyikan; navigasi memakai bilah horizontal */
[data-testid="stSidebar"], [data-testid="stSidebarNav"],
[data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {display:none !important;}

/* Bilah navigasi */
.st-key-navbar {border-bottom:1px solid #E2E8F0; padding-bottom:0.7rem; margin-bottom:1rem;}
.brand {display:flex; align-items:center; gap:0.65rem;}
.brand-logo {width:36px; height:36px; border-radius:10px; color:#FFFFFF;
    background:linear-gradient(135deg,#2563EB 0%,#60A5FA 100%);
    display:flex; align-items:center; justify-content:center; flex:0 0 auto;}
.brand-logo svg {width:20px; height:20px;}
.brand-name {font-size:1rem; font-weight:700; color:#1E293B; line-height:1.2;}
.brand-sub {font-size:0.74rem; color:#64748B; line-height:1.2;}
a[data-testid="stPageLink-NavLink"] {border-radius:8px; padding:0.45rem 0.8rem; justify-content:center;
    border-bottom:2px solid transparent;}
a[data-testid="stPageLink-NavLink"] p {color:#64748B !important; font-size:0.9rem; font-weight:600;}
a[data-testid="stPageLink-NavLink"]:hover {background:#F1F5F9;}
a[data-testid="stPageLink-NavLink"][aria-current="page"] {background:#EFF6FF; border-bottom-color:#2563EB;}
a[data-testid="stPageLink-NavLink"][aria-current="page"] p {color:#2563EB !important;}

/* Header halaman */
.hdr {position:relative; display:flex; justify-content:space-between; align-items:center; gap:1rem;
    flex-wrap:wrap; padding:1.1rem 1.4rem 1.1rem 1.8rem; border:1px solid #E2E8F0; border-radius:14px;
    background:linear-gradient(135deg,#FFFFFF 0%,#EFF6FF 100%); box-shadow:0 1px 2px rgba(15,23,42,0.04);
    margin-bottom:1rem; overflow:hidden;}
.hdr::before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px;
    background:linear-gradient(180deg,#2563EB 0%,#60A5FA 100%);}
.hdr-title {font-size:clamp(1.4rem, 2.4vw, 1.8rem); font-weight:700; color:#1E293B; line-height:1.2;}
.hdr-sub {font-size:0.92rem; color:#64748B; margin-top:4px; line-height:1.4;}
.hdr-badges {display:flex; gap:0.5rem; flex-wrap:wrap;}
.hdr-badge {background:#FFFFFF; border:1px solid #E2E8F0; border-radius:10px; padding:0.5rem 0.85rem;}
.hdr-badge span {display:block; font-size:0.7rem; color:#64748B; text-transform:uppercase; letter-spacing:0.04em;}
.hdr-badge b {font-size:0.9rem; color:#1E293B;}

/* Panel dan form */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:#FFFFFF; border:1px solid #E2E8F0 !important; border-radius:12px !important;}
[data-testid="stWidgetLabel"] p {color:#475569 !important; font-size:0.8rem; font-weight:600;}
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div {
    background:#FFFFFF !important; border-color:#CBD5E1 !important; color:#1E293B !important;}
[data-baseweb="input"] input, [data-baseweb="base-input"] input, [data-baseweb="select"] input {
    color:#1E293B !important; -webkit-text-fill-color:#1E293B !important; font-size:0.88rem;}
input:disabled {-webkit-text-fill-color:#64748B !important;}
[data-baseweb="popover"], [data-baseweb="popover"] ul, [data-baseweb="menu"], [data-baseweb="calendar"] {
    background:#FFFFFF !important; color:#1E293B !important;}
[data-baseweb="menu"] li, [data-baseweb="menu"] li * {color:#1E293B !important; font-size:0.88rem;}
[data-baseweb="menu"] li:hover {background:#F1F5F9 !important;}

/* Tombol: utama = biru solid, sekunder = putih berbingkai */
[data-testid="stBaseButton-primary"] {background:#2563EB; border:1px solid #2563EB; border-radius:8px; min-height:2.6rem;}
[data-testid="stBaseButton-primary"] p {color:#FFFFFF !important; font-size:0.9rem; font-weight:600;}
[data-testid="stBaseButton-primary"]:hover {background:#1D4ED8; border-color:#1D4ED8;}
[data-testid="stBaseButton-primary"]:disabled {background:#CBD5E1; border-color:#CBD5E1;}
[data-testid="stBaseButton-secondary"] {background:#FFFFFF; border:1px solid #CBD5E1; border-radius:8px; min-height:2.6rem;}
[data-testid="stBaseButton-secondary"] p {color:#1E293B !important; font-size:0.9rem; font-weight:600;}
[data-testid="stBaseButton-secondary"]:hover {border-color:#2563EB; background:#EFF6FF;}
[data-testid="stBaseButton-secondary"]:hover p {color:#2563EB !important;}

/* Notifikasi */
[data-testid="stAlert"] {border-radius:10px;}
</style>
"""


def terapkan_tema():
    """Menyuntikkan CSS bersama. Panggil setelah CSS khusus halaman."""
    st.markdown(_CSS, unsafe_allow_html=True)


def render_navigasi():
    """Bilah atas: identitas di kiri, menu halaman berdekatan di kanan."""
    with st.container(key="navbar"):
        kiri, kanan = st.columns([5, 3], vertical_alignment="center", gap="small")

        with kiri:
            st.markdown(
                f'<div class="brand"><div class="brand-logo">{_IKON_CETAK}</div>'
                '<div><div class="brand-name">Percetakan CV. XYZ</div>'
                '<div class="brand-sub">Business Intelligence</div></div></div>',
                unsafe_allow_html=True,
            )

        with kanan:
            menu1, menu2 = st.columns([1, 1.3], vertical_alignment="center", gap="small")

            with menu1:
                st.page_link("app.py", label="Dashboard", icon=":material/dashboard:")

            with menu2:
                st.page_link(
                    "pages/1_Input_Transaksi.py",
                    label="Input Transaksi",
                    icon=":material/edit_note:",
                )


def render_header(judul, subjudul, lencana=()):
    """Header halaman. lencana = daftar (label, nilai)."""
    badge = "".join(
        f'<div class="hdr-badge"><span>{html.escape(str(k))}</span><b>{html.escape(str(v))}</b></div>'
        for k, v in lencana
    )
    st.markdown(
        '<div class="hdr"><div>'
        f'<div class="hdr-title">{html.escape(judul)}</div>'
        f'<div class="hdr-sub">{html.escape(subjudul)}</div></div>'
        f'<div class="hdr-badges">{badge}</div></div>',
        unsafe_allow_html=True,
    )
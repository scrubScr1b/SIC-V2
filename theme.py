"""Tema UI ORBIT untuk halaman aplikasi (setelah login).

Isi:
  - apply_theme()         : CSS global (chat, sidebar, tabel, tombol, animasi)
  - render_header()       : banner animasi di bagian atas
  - sidebar_user_card()   : kartu pengguna di sidebar
  - sidebar_hide_button() : tombol "Sembunyikan Sidebar" (di dalam sidebar)
  - sidebar_show_button() : tombol melayang "Menu" saat sidebar disembunyikan
  - render_welcome()      : sambutan + tombol contoh pertanyaan saat chat masih kosong
"""

from __future__ import annotations

import html

import streamlit as st


def _compact(block: str) -> str:
    # Hapus indentasi & baris kosong agar Markdown tidak menganggap HTML sebagai blok kode
    return "\n".join(line.strip() for line in block.strip().splitlines() if line.strip())


# =========================================================
# CSS
# =========================================================

_APP_CSS = """
<style>
@keyframes orb-fade-up { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: translateY(0); } }
@keyframes orb-sidebar-in { from { opacity: 0; transform: translateX(-24px); } to { opacity: 1; transform: translateX(0); } }
@keyframes orb-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
@keyframes orb-float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
@keyframes orb-shine { from { background-position: 200% center; } to { background-position: -200% center; } }
@keyframes orb-sweep { 0% { left: -80%; } 60%, 100% { left: 140%; } }
@keyframes orb-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
@keyframes orb-pulse-ring { 0% { box-shadow: 0 0 0 0 rgba(34,197,94,0.55); } 100% { box-shadow: 0 0 0 9px rgba(34,197,94,0); } }
@keyframes orb-glow { 0%, 100% { box-shadow: 0 6px 20px rgba(14,165,233,0.25); } 50% { box-shadow: 0 6px 30px rgba(14,165,233,0.55); } }

/* ---------- latar halaman ---------- */
[data-testid="stAppViewContainer"] {
    background-image:
        radial-gradient(620px 420px at 92% -6%, rgba(14,165,233,0.13), transparent 62%),
        radial-gradient(520px 420px at -6% 106%, rgba(30,58,138,0.16), transparent 62%);
    background-attachment: fixed;
}
footer { visibility: hidden; }

/* ---------- banner atas ---------- */
.orb-appbar {
    position: relative; isolation: isolate; overflow: hidden;
    display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
    padding: 22px 28px; margin-bottom: 18px; border-radius: 20px; color: #fff;
    background: linear-gradient(120deg, #0f172a 0%, #1e3a8a 55%, #0ea5e9 130%);
    box-shadow: 0 14px 36px rgba(30,58,138,0.28);
    animation: orb-fade-up 0.6s ease backwards;
}
.orb-appbar::after {
    content: ""; position: absolute; inset: 0; z-index: -1; pointer-events: none;
    background-image:
        radial-gradient(1.5px 1.5px at 8% 30%, rgba(255,255,255,0.9), transparent 100%),
        radial-gradient(1.5px 1.5px at 22% 78%, rgba(255,255,255,0.7), transparent 100%),
        radial-gradient(2px 2px at 41% 22%, rgba(255,255,255,0.8), transparent 100%),
        radial-gradient(1.5px 1.5px at 63% 70%, rgba(255,255,255,0.7), transparent 100%),
        radial-gradient(2px 2px at 78% 28%, rgba(255,255,255,0.9), transparent 100%),
        radial-gradient(1.5px 1.5px at 92% 66%, rgba(255,255,255,0.7), transparent 100%);
    animation: orb-blink 4.5s ease-in-out infinite;
}
.orb-appbar-rings { position: absolute; right: 90px; top: 50%; width: 210px; height: 210px; margin-top: -105px; z-index: -1; opacity: 0.5; pointer-events: none; }
.orb-appbar-rings span { position: absolute; border: 1px solid rgba(255,255,255,0.4); border-radius: 50%; }
.orb-appbar-rings .r1 { inset: 0; animation: orb-spin 20s linear infinite; }
.orb-appbar-rings .r2 { inset: 42px; animation: orb-spin 12s linear infinite reverse; }
.orb-appbar-rings i { position: absolute; top: -4px; left: 50%; width: 8px; height: 8px; margin-left: -4px; border-radius: 50%; background: #7dd3fc; box-shadow: 0 0 12px 2px #38bdf8; }
.orb-appbar-left { display: flex; align-items: center; gap: 16px; }
.orb-appbar-logo {
    width: 54px; height: 54px; border-radius: 16px; display: flex; align-items: center; justify-content: center;
    font-size: 1.9rem; background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.28);
    backdrop-filter: blur(6px); animation: orb-float 4s ease-in-out infinite;
}
.orb-appbar-title {
    font-size: 1.65rem; font-weight: 800; letter-spacing: 0.07em; line-height: 1.15;
    background: linear-gradient(100deg, #ffffff 20%, #7dd3fc 40%, #ffffff 60%); background-size: 200% auto;
    -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; color: transparent;
    animation: orb-shine 7s linear infinite;
}
.orb-appbar-sub { font-size: 0.82rem; opacity: 0.88; margin-top: 3px; }
.orb-appbar-user {
    display: inline-flex; align-items: center; gap: 9px; padding: 7px 15px; border-radius: 999px;
    background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.26); backdrop-filter: blur(6px);
    font-size: 0.88rem; font-weight: 600;
}
.orb-dot { width: 9px; height: 9px; border-radius: 50%; background: #22c55e; animation: orb-pulse-ring 1.6s ease-out infinite; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {
    background-image: linear-gradient(180deg, rgba(30,58,138,0.12), rgba(14,165,233,0.05));
    border-right: 1px solid rgba(128,128,128,0.22);
    animation: orb-sidebar-in 0.4s ease;
}
[data-testid="stSidebar"] [data-testid="stMetric"] {
    background: rgba(128,128,128,0.08); border: 1px solid rgba(128,128,128,0.22); border-left: 4px solid #0ea5e9;
    border-radius: 12px; padding: 10px 14px; margin-bottom: 4px;
    transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
    animation: orb-fade-up 0.5s ease backwards;
}
[data-testid="stSidebar"] [data-testid="stMetric"]:hover { transform: translateX(5px); box-shadow: 0 8px 20px rgba(14,165,233,0.16); border-left-color: #7dd3fc; }
[data-testid="stSidebar"] [data-testid="stMetricValue"] { font-weight: 800; }
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 { font-size: 1.05rem; }
.orb-usercard {
    display: flex; align-items: center; gap: 12px; padding: 12px 14px; margin-bottom: 12px; border-radius: 14px;
    background: linear-gradient(135deg, rgba(30,58,138,0.2), rgba(14,165,233,0.12));
    border: 1px solid rgba(14,165,233,0.35); animation: orb-fade-up 0.5s ease backwards;
}
.orb-avatar {
    width: 40px; height: 40px; border-radius: 12px; display: flex; align-items: center; justify-content: center;
    font-weight: 800; font-size: 1.1rem; color: #fff; background: linear-gradient(135deg, #1e3a8a, #0ea5e9);
}
.orb-usercard .name { font-weight: 700; line-height: 1.2; }
.orb-usercard .role { font-size: 0.78rem; opacity: 0.75; display: flex; align-items: center; gap: 6px; margin-top: 2px; }

/* tombol hide / show sidebar */
.st-key-orb_hide_sb button { border-radius: 12px; border: 1px dashed rgba(128,128,128,0.5); background: transparent; transition: all 0.25s ease; }
.st-key-orb_hide_sb button:hover { border-style: solid; border-color: #0ea5e9; transform: translateX(-3px); }
.st-key-orb_show_sb { position: fixed; top: 0.75rem; left: 0.9rem; z-index: 1000001; width: auto !important; animation: orb-fade-up 0.4s ease backwards; }
.st-key-orb_show_sb button {
    border-radius: 999px; padding: 6px 16px; font-weight: 700; color: #fff !important; border: 0;
    background: linear-gradient(135deg, #1e3a8a, #0ea5e9); animation: orb-glow 2.6s ease-in-out infinite;
    transition: transform 0.2s ease;
}
.st-key-orb_show_sb button:hover { transform: translateY(-2px) scale(1.04); }

/* ---------- tombol umum ---------- */
.stButton > button { border-radius: 12px; transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease; }
.stButton > button:hover { transform: translateY(-2px); box-shadow: 0 8px 18px rgba(14,165,233,0.22); border-color: #0ea5e9; }

/* ---------- chat ---------- */
[data-testid="stChatMessage"] {
    border: 1px solid rgba(128,128,128,0.22); border-radius: 18px; padding: 14px 18px; margin-bottom: 12px;
    background: rgba(128,128,128,0.05); animation: orb-fade-up 0.45s ease backwards;
    transition: box-shadow 0.25s ease, border-color 0.25s ease;
}
[data-testid="stChatMessage"]:hover { border-color: rgba(14,165,233,0.5); box-shadow: 0 8px 22px rgba(14,165,233,0.1); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: linear-gradient(135deg, rgba(30,58,138,0.18), rgba(14,165,233,0.1)); border-color: rgba(30,58,138,0.4);
}
[data-testid="stChatMessage"] h3 {
    font-size: 1.08rem; margin: 1.1rem 0 0.6rem; padding: 2px 0 2px 12px; border-left: 4px solid #0ea5e9; line-height: 1.3;
}
[data-testid="stChatMessage"] strong { color: inherit; }
[data-testid="stChatInput"] { border-radius: 16px; transition: box-shadow 0.25s ease; }
[data-testid="stChatInput"]:focus-within { box-shadow: 0 0 0 3px rgba(14,165,233,0.35), 0 12px 30px rgba(14,165,233,0.16); }

/* ---------- status, expander, tabel ---------- */
[data-testid="stExpander"], [data-testid="stStatus"] {
    border-radius: 14px !important; border: 1px solid rgba(128,128,128,0.25) !important; overflow: hidden;
}
[data-testid="stDataFrame"] {
    border-radius: 12px; overflow: hidden; border: 1px solid rgba(128,128,128,0.25);
    box-shadow: 0 4px 16px rgba(0,0,0,0.06); animation: orb-fade-up 0.5s ease backwards;
}

/* ---------- sambutan + contoh pertanyaan ---------- */
.orb-welcome { text-align: center; padding: 34px 10px 10px; animation: orb-fade-up 0.6s ease backwards; }
.orb-welcome .emoji { font-size: 3.2rem; display: inline-block; animation: orb-float 4s ease-in-out infinite; }
.orb-welcome h2 { margin: 6px 0 4px; font-size: 1.6rem; font-weight: 800; }
.orb-welcome p { opacity: 0.7; margin: 0 0 8px; }
[class*="st-key-orb_ex_"] button {
    border-radius: 14px; text-align: left; padding: 12px 16px; position: relative; overflow: hidden;
    border: 1px solid rgba(128,128,128,0.28); background: rgba(14,165,233,0.07);
}
[class*="st-key-orb_ex_"] button:hover { background: rgba(14,165,233,0.16); transform: translateY(-3px); }
[class*="st-key-orb_ex_"] button::after {
    content: ""; position: absolute; top: 0; left: -80%; width: 45%; height: 100%; transform: skewX(-20deg);
    background: linear-gradient(120deg, transparent, rgba(255,255,255,0.35), transparent);
}
[class*="st-key-orb_ex_"] button:hover::after { animation: orb-sweep 0.9s ease; }

/* scrollbar tipis */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: rgba(128,128,128,0.4); border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: rgba(14,165,233,0.7); }

@media (max-width: 700px) {
    .orb-appbar { padding: 16px; }
    .orb-appbar-title { font-size: 1.3rem; }
    .orb-appbar-rings { display: none; }
}
@media (prefers-reduced-motion: reduce) {
    .orb-appbar, .orb-appbar::after, .orb-appbar-rings span, .orb-appbar-logo, .orb-appbar-title, .orb-dot,
    [data-testid="stChatMessage"], [data-testid="stSidebar"], [data-testid="stSidebar"] [data-testid="stMetric"],
    [data-testid="stDataFrame"], .orb-welcome, .orb-welcome .emoji, .st-key-orb_show_sb, .st-key-orb_show_sb button,
    .orb-usercard { animation: none !important; transition: none !important; }
}
</style>
"""

_HIDE_SIDEBAR_CSS = """
<style>
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] { display: none !important; }
</style>
"""


# =========================================================
# KOMPONEN
# =========================================================

def init_sidebar_state() -> None:
    st.session_state.setdefault("sidebar_open", True)


def apply_theme(sidebar_open: bool = True) -> None:
    st.markdown(_APP_CSS, unsafe_allow_html=True)
    if not sidebar_open:
        st.markdown(_HIDE_SIDEBAR_CSS, unsafe_allow_html=True)


def render_header(username: str | None = None) -> None:
    user = html.escape(username or "")
    user_chip = f'<div class="orb-appbar-user"><span class="orb-dot"></span>{user}</div>' if user else ""
    st.markdown(
        _compact(f"""
<div class="orb-appbar">
    <div class="orb-appbar-rings"><span class="r1"><i></i></span><span class="r2"><i></i></span></div>
    <div class="orb-appbar-left">
        <div class="orb-appbar-logo">🛰️</div>
        <div>
            <div class="orb-appbar-title">ORBIT AI AGENT</div>
            <div class="orb-appbar-sub">Operational Records &amp; Business Intelligence Technology · Asisten AI untuk pencarian &amp; analisa</div>
        </div>
    </div>
    {user_chip}
</div>
"""),
        unsafe_allow_html=True,
    )


def sidebar_user_card(username: str | None) -> None:
    name = html.escape(username or "Pengguna")
    initial = html.escape((username or "P")[:1].upper())
    st.sidebar.markdown(
        _compact(f"""
<div class="orb-usercard">
    <div class="orb-avatar">{initial}</div>
    <div><div class="name">{name}</div><div class="role"><span class="orb-dot"></span>Online</div></div>
</div>
"""),
        unsafe_allow_html=True,
    )


def sidebar_hide_button() -> None:
    """Tombol di dalam sidebar untuk menyembunyikannya."""
    # if st.sidebar.button("◀  Sembunyikan Sidebar", key="orb_hide_sb", width="stretch"):
    #     st.session_state.sidebar_open = False
    #     st.rerun()


def sidebar_show_button() -> None:
    """Tombol melayang di pojok kiri atas untuk menampilkan sidebar kembali."""
    if st.button("☰  Menu", key="orb_show_sb"):
        st.session_state.sidebar_open = True
        st.rerun()


def render_welcome(examples: list[str]) -> str | None:
    """Sambutan saat chat kosong. Mengembalikan pertanyaan contoh yang diklik (jika ada)."""
    st.markdown(
        _compact("""
<div class="orb-welcome">
    <div class="emoji">🛰️</div>
    <h2>Apa yang ingin Anda ketahui?</h2>
    <p>Pilih salah satu contoh di bawah, atau ketik pertanyaan Anda.</p>
</div>
"""),
        unsafe_allow_html=True,
    )
    clicked = None
    columns = st.columns(2)
    for i, question in enumerate(examples):
        if columns[i % 2].button(question, key=f"orb_ex_{i}", width="stretch"):
            clicked = question
    return clicked

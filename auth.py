"""Login sederhana untuk ORBIT.

Akun disimpan di .streamlit/secrets.toml (password berupa hash, bukan teks biasa):

    [users]
    admin = "<hasil dari: python auth.py>"

Membuat hash password:   python auth.py
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sys
import time

import streamlit as st

ITERATIONS = 200_000
MAX_ATTEMPTS = 5      # salah password berturut-turut
LOCK_SECONDS = 30     # lama pemblokiran sementara


# =========================================================
# PASSWORD HASHING
# =========================================================

def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERATIONS
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
        candidate = hash_password(password, salt).split("$", 1)[1]
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(candidate, digest)


_DUMMY_HASH = hash_password("dummy-password")


def load_users() -> dict:
    from admin_db import get_conn
    with get_conn() as con:
        rows = con.execute("SELECT username,password_hash FROM users WHERE is_active=1").fetchall()
    return {row["username"]: row["password_hash"] for row in rows}


def check_login(username: str, password: str) -> bool:
    from admin_db import authenticate_user
    ok = authenticate_user(username, password, verify_password)
    if not ok:
        verify_password(password, _DUMMY_HASH)
    return ok


# =========================================================
# UI
# =========================================================

LOGIN_CSS = """
<style>
@keyframes login-rise { from { opacity: 0; transform: translateY(26px); } to { opacity: 1; transform: translateY(0); } }
@keyframes login-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
@keyframes login-float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
@keyframes login-shine { from { background-position: 200% center; } to { background-position: -200% center; } }

[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] { display: none; }
[data-testid="stAppViewContainer"] {
    background-image:
        radial-gradient(560px 420px at 88% -4%, rgba(14,165,233,0.16), transparent 62%),
        radial-gradient(520px 420px at -4% 104%, rgba(30,58,138,0.2), transparent 62%);
    background-attachment: fixed;
}
.block-container { max-width: 480px; padding-top: 3.5rem; }

.login-emblem { position: relative; width: 104px; height: 104px; margin: 0 auto 14px; animation: login-float 4s ease-in-out infinite; }
.login-emblem .ring { position: absolute; inset: 0; border: 1px solid rgba(14,165,233,0.55); border-radius: 50%; animation: login-spin 14s linear infinite; }
.login-emblem .ring.r2 { inset: 14px; border-color: rgba(30,58,138,0.55); animation-duration: 9s; animation-direction: reverse; }
.login-emblem .ring i { position: absolute; top: -5px; left: 50%; width: 10px; height: 10px; margin-left: -5px; border-radius: 50%; background: #38bdf8; box-shadow: 0 0 14px 2px #38bdf8; }
.login-emblem .core {
    position: absolute; inset: 28px; display: flex; align-items: center; justify-content: center; font-size: 1.9rem;
    border-radius: 50%; background: linear-gradient(135deg, #1e3a8a, #0ea5e9); box-shadow: 0 10px 26px rgba(14,165,233,0.4);
}

.login-title {
    text-align: center; font-size: 2.3rem; font-weight: 800; letter-spacing: 0.1em; margin: 0;
    background: linear-gradient(100deg, #1e3a8a 20%, #0ea5e9 45%, #1e3a8a 70%); background-size: 200% auto;
    -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; color: transparent;
    animation: login-shine 6s linear infinite;
}
.login-sub { text-align: center; opacity: 0.7; margin: 4px 0 22px 0; }

[data-testid="stForm"] {
    border: 1px solid rgba(128,128,128,0.28); border-radius: 22px; padding: 26px;
    background: rgba(128,128,128,0.06); backdrop-filter: blur(8px);
    box-shadow: 0 20px 50px rgba(14,165,233,0.14); animation: login-rise 0.7s ease backwards;
}
[data-testid="stForm"] input { border-radius: 12px; }
[data-testid="stTextInput"] > div:focus-within { box-shadow: 0 0 0 3px rgba(14,165,233,0.3); border-radius: 12px; }
div.stButton > button, [data-testid="stForm"] button {
    border-radius: 12px; transition: transform 0.2s ease, box-shadow 0.2s ease;
}
div.stButton > button:hover, [data-testid="stForm"] button:hover { transform: translateY(-2px); box-shadow: 0 10px 22px rgba(14,165,233,0.28); }
[data-testid="stForm"] button[kind="primaryFormSubmit"],
[data-testid="stForm"] button[data-testid="stBaseButton-primaryFormSubmit"] {
    border: 0; color: #ffffff; background-image: linear-gradient(135deg, #1e3a8a, #0ea5e9);
}
@media (prefers-reduced-motion: reduce) {
    .login-emblem, .login-emblem .ring, .login-title, [data-testid="stForm"] { animation: none !important; }
}
</style>
"""


def show_login() -> None:
    """Tampilkan form login. Panggil st.stop() setelahnya di file utama."""
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="login-emblem"><span class="ring"><i></i></span><span class="ring r2"></span>'
        '<span class="core">🛰️</span></div>'
        '<p class="login-title">ORBIT</p>',
        unsafe_allow_html=True,
    )
    st.markdown('<p class="login-sub">Silakan masuk untuk melanjutkan</p>', unsafe_allow_html=True)

    if not load_users():
        st.error(
            "Belum ada akun. Tambahkan bagian [users] di .streamlit/secrets.toml "
            "(buat hash password dengan menjalankan: python auth.py)."
        )
        return

    locked_until = st.session_state.get("login_locked_until", 0)
    remaining = int(locked_until - time.time())
    locked = remaining > 0

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button(
            "Masuk", type="primary", width="stretch", disabled=locked
        )

    if locked:
        st.warning(f"Terlalu banyak percobaan. Coba lagi dalam {remaining} detik.")

    if submitted and not locked:
        if check_login(username.strip(), password):
            from admin_db import create_session
            st.session_state.authenticated = True
            st.session_state.username = username.strip()
            st.session_state.session_id = create_session(username.strip())
            st.session_state.login_attempts = 0
            st.rerun()
        else:
            from admin_db import log_event
            log_event(username.strip() or "unknown", "LOGIN_FAILED", "Login gagal", status="failed")
            attempts = st.session_state.get("login_attempts", 0) + 1
            st.session_state.login_attempts = attempts
            if attempts >= MAX_ATTEMPTS:
                st.session_state.login_locked_until = time.time() + LOCK_SECONDS
                st.session_state.login_attempts = 0
                st.error(f"Terlalu banyak percobaan. Diblokir {LOCK_SECONDS} detik.")
            else:
                st.error(
                    f"Username atau password salah "
                    f"(percobaan {attempts}/{MAX_ATTEMPTS})."
                )

    if st.button("← Kembali ke Beranda", width="stretch"):
        st.session_state.started = False
        st.rerun()


def logout() -> None:
    from admin_db import close_session
    close_session(st.session_state.get("session_id"), st.session_state.get("username", ""))
    st.session_state.authenticated = False
    st.session_state.username = None
    st.session_state.session_id = None
    st.session_state.messages = []      # hapus riwayat chat milik sesi sebelumnya


# =========================================================
# CLI: python auth.py  -> membuat baris untuk secrets.toml
# =========================================================

if __name__ == "__main__":
    import getpass

    name = input("Username : ").strip()
    pw = getpass.getpass("Password : ")
    if not name or not pw:
        sys.exit("Username dan password tidak boleh kosong.")
    print("\nSalin baris berikut ke bagian [users] di .streamlit/secrets.toml:\n")
    print(f'{name} = "{hash_password(pw)}"')
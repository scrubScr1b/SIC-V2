# SIC-V4 — Superadmin & Monitoring (SQLite)

## Fitur tambahan
- Portal Superadmin dengan login terpisah dari login user.
- User management: buat akun, ubah nama/role/status, reset password, hapus akun.
- Monitoring sesi login, sesi aktif, riwayat login/logout, IP (jika nanti diisi dari reverse proxy) dan user-agent (kolom disediakan).
- Statistik jumlah pertanyaan AI per user dan riwayat pertanyaan.
- System/audit logs termasuk login gagal dan perubahan akun.
- Database SQLite otomatis dibuat sebagai `orbit_admin.db` di folder aplikasi.

## Setup Superadmin
1. Buat hash password memakai fungsi yang sudah ada di `auth.py`:
   ```bash
   python -c "from auth import hash_password; print(hash_password('GANTI_PASSWORD_KUAT'))"
   ```
2. Tambahkan ke `.streamlit/secrets.toml`:
   ```toml
   [superadmins]
   superadmin = "TEMPEL_HASH_PASSWORD_DI_SINI"
   ```
3. Akun user lama di `[users]` pada `secrets.toml` akan dimigrasikan otomatis ke SQLite pada startup pertama. Password lama tetap berlaku.
4. Jalankan seperti biasa:
   ```bash
   streamlit run RAG_demo.py
   ```
5. Di landing page klik **Portal Superadmin**. Login user biasa tetap melalui tombol **Mulai Gunakan ORBIT**.

## Catatan penting
- Jangan commit `orbit_admin.db`, `.streamlit/secrets.toml`, atau folder `Data/` ke repository publik.
- Tambahkan ke `.gitignore`:
  ```gitignore
  orbit_admin.db
  orbit_admin.db-shm
  orbit_admin.db-wal
  .streamlit/secrets.toml
  ```
- SQLite cocok untuk pemakaian lokal/satu instance. Untuk multi-instance/server dengan banyak proses paralel, pindah ke PostgreSQL.
- Status online memakai heartbeat saat ada interaksi/rerun dan ambang 120 detik. Tab yang diam bisa tampak offline; implementasi heartbeat periodik memerlukan komponen refresh/fragment yang sesuai versi Streamlit.
- IP dan user-agent disiapkan sebagai kolom, tetapi belum diambil otomatis karena Streamlit tidak menyediakan akses request headers yang konsisten pada semua hosting. Jangan mengandalkan IP sebagai identitas user.
- Audit log menyimpan teks pertanyaan AI. Pastikan pengguna diberi pemberitahuan, batasi akses, dan tetapkan masa retensi sesuai kebijakan perusahaan.
- Reset password mengubah hash di SQLite; akun yang sudah dimigrasikan tidak lagi mengikuti perubahan password di `secrets.toml`.

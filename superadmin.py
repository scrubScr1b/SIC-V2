import streamlit as st
from admin_db import (verify_superadmin, log_event, summary, get_active_sessions,
                      user_statistics, query_df, add_user, update_user,
                      reset_user_password, delete_user)
from auth import hash_password

CSS = """<style>.sa-wrap{padding:8px 0}.sa-kicker{color:#64748b;font-size:.8rem;letter-spacing:.12em;font-weight:700}.sa-title{font-size:2rem;font-weight:800;margin:0}.sa-sub{color:var(--text-color);opacity:.65;margin-top:2px}</style>"""

def show_superadmin_login():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="sa-wrap"><div class="sa-kicker">SECURE ADMINISTRATION</div><div class="sa-title">Superadmin Portal</div><div class="sa-sub">Login terpisah untuk pengelola sistem</div></div>',unsafe_allow_html=True)
    with st.form('superadmin_login'):
        username=st.text_input('Username Superadmin')
        password=st.text_input('Password',type='password')
        ok=st.form_submit_button('Masuk Superadmin',type='primary',width='stretch')
    if ok:
        if verify_superadmin(username.strip(),password):
            st.session_state.superadmin_authenticated=True
            st.session_state.superadmin_username=username.strip()
            log_event(username.strip(),'SUPERADMIN_LOGIN','Superadmin login berhasil')
            st.rerun()
        else:
            log_event(username.strip() or 'unknown','SUPERADMIN_LOGIN_FAILED','Login superadmin gagal','failed')
            st.error('Username atau password Superadmin salah.')
    if st.button('← Kembali ke halaman utama'):
        st.session_state.portal='user'; st.rerun()

def show_superadmin():
    st.markdown(CSS,unsafe_allow_html=True)
    st.markdown('<div class="sa-kicker">SYSTEM CONTROL CENTER</div><div class="sa-title">Superadmin Dashboard</div><div class="sa-sub">Monitoring akun, sesi login, penggunaan AI, dan audit aktivitas</div>',unsafe_allow_html=True)
    if st.sidebar.button('Keluar dari Superadmin',width='stretch'):
        log_event(st.session_state.get('superadmin_username','superadmin'),'SUPERADMIN_LOGOUT','Superadmin logout')
        st.session_state.superadmin_authenticated=False; st.session_state.portal='user'; st.rerun()
    page=st.sidebar.radio('Menu Superadmin',['Dashboard','User Management','Session Monitoring','User Activity','System Logs'])
    if page=='Dashboard':
        m=summary(); cols=st.columns(4)
        for col,label,value in zip(cols,['Total User','Sedang Online','Login Hari Ini','Pertanyaan AI Hari Ini'],[m['users'],m['online'],m['sessions_today'],m['queries_today']]): col.metric(label,value)
        st.subheader('Sesi yang sedang aktif')
        active=get_active_sessions()
        if active.empty: st.info('Belum ada sesi user yang aktif.')
        else: st.dataframe(active.drop(columns=['session_id']),use_container_width=True,hide_index=True)
        st.caption('Status online berdasarkan aktivitas terakhir dalam 120 detik. Heartbeat diperbarui saat aplikasi menerima interaksi/rerun.')
        st.subheader('Ringkasan penggunaan per user')
        stats=user_statistics()
        if not stats.empty: st.dataframe(stats,use_container_width=True,hide_index=True)
    elif page=='User Management':
        st.subheader('Buat akun user')
        with st.form('create_user'):
            a,b=st.columns(2); username=a.text_input('Username'); display=b.text_input('Nama tampilan')
            c,d=st.columns(2); password=c.text_input('Password awal',type='password'); role=d.selectbox('Role',['user','admin'])
            submitted=st.form_submit_button('Buat akun',type='primary')
        if submitted:
            if not username.strip() or not password: st.error('Username dan password wajib diisi.')
            else:
                try: add_user(username.strip(),hash_password(password),display.strip(),role); st.success('Akun berhasil dibuat.'); st.rerun()
                except Exception as e: st.error(f'Gagal membuat akun: {e}')
        st.divider(); st.subheader('Daftar akun')
        stats=user_statistics()
        if not stats.empty:
            st.dataframe(stats,use_container_width=True,hide_index=True)
            selected=st.selectbox('Pilih username untuk dikelola',stats['username'].tolist())
            row=stats[stats.username==selected].iloc[0]
            with st.form('edit_user'):
                display=st.text_input('Nama tampilan',str(row.display_name or ''))
                role=st.selectbox('Role',['user','admin'],index=0 if row.role=='user' else 1)
                active=st.checkbox('Akun aktif',value=bool(row.is_active))
                save=st.form_submit_button('Simpan perubahan')
            if save: update_user(selected,display,role,active); st.success('Data user diperbarui.'); st.rerun()
            with st.expander('Reset password'):
                newpw=st.text_input('Password baru',type='password',key='resetpw')
                if st.button('Reset password user'):
                    if len(newpw)<8: st.error('Gunakan minimal 8 karakter.')
                    else: reset_user_password(selected,hash_password(newpw)); st.success('Password berhasil direset.')
            with st.expander('Hapus akun'):
                st.warning('Penghapusan akun tidak menghapus riwayat audit dan sesi lama.')
                if st.button('Hapus akun terpilih',type='secondary'):
                    delete_user(selected); st.success('Akun dihapus.'); st.rerun()
        else: st.info('Belum ada akun user. Tambahkan akun melalui form di atas.')
    elif page=='Session Monitoring':
        st.subheader('Sesi aktif'); active=get_active_sessions()
        if active.empty: st.info('Tidak ada sesi aktif.')
        else: st.dataframe(active,use_container_width=True,hide_index=True)
        st.subheader('Riwayat login')
        df=query_df('SELECT username,login_at,last_seen,logout_at,status,ip_address,user_agent FROM user_sessions ORDER BY login_at DESC LIMIT 500')
        st.dataframe(df,use_container_width=True,hide_index=True)
    elif page=='User Activity':
        stats=user_statistics(); names=['Semua user']+(stats.username.tolist() if not stats.empty else [])
        selected=st.selectbox('Filter user',names)
        if selected=='Semua user': df=query_df("SELECT event_time,username,event_type,detail,status,session_id FROM activity_logs WHERE event_type='AI_QUERY' ORDER BY event_time DESC LIMIT 1000")
        else: df=query_df("SELECT event_time,username,event_type,detail,status,session_id FROM activity_logs WHERE event_type='AI_QUERY' AND username=? ORDER BY event_time DESC LIMIT 1000",(selected,))
        st.dataframe(df,use_container_width=True,hide_index=True)
    elif page=='System Logs':
        c1,c2=st.columns(2); event=c1.selectbox('Jenis event',['Semua','LOGIN','LOGIN_FAILED','LOGOUT','AI_QUERY','SUPERADMIN_LOGIN','SUPERADMIN_LOGIN_FAILED','USER_CREATED','USER_UPDATED','PASSWORD_RESET','USER_DELETED'])
        limit=c2.selectbox('Jumlah data',[100,250,500,1000],index=1)
        if event=='Semua': df=query_df('SELECT event_time,username,event_type,detail,status,session_id,metadata FROM activity_logs ORDER BY event_time DESC LIMIT ?', (limit,))
        else: df=query_df('SELECT event_time,username,event_type,detail,status,session_id,metadata FROM activity_logs WHERE event_type=? ORDER BY event_time DESC LIMIT ?', (event,limit))
        st.dataframe(df,use_container_width=True,hide_index=True)

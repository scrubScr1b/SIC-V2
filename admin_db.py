from __future__ import annotations
import json, secrets, sqlite3
from datetime import datetime
from pathlib import Path
import streamlit as st

DB_PATH = Path(__file__).resolve().parent / "orbit_admin.db"
ONLINE_SECONDS = 120

def now_iso(): return datetime.now().astimezone().isoformat(timespec="seconds")
def get_conn():
    c=sqlite3.connect(DB_PATH,timeout=15,check_same_thread=False); c.row_factory=sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA foreign_keys=ON"); return c

def init_db():
    with get_conn() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY,password_hash TEXT NOT NULL,display_name TEXT DEFAULT '',role TEXT NOT NULL DEFAULT 'user',is_active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS user_sessions(session_id TEXT PRIMARY KEY,username TEXT NOT NULL,login_at TEXT NOT NULL,last_seen TEXT NOT NULL,logout_at TEXT,ip_address TEXT DEFAULT '',user_agent TEXT DEFAULT '',status TEXT NOT NULL DEFAULT 'active');
        CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(username);
        CREATE INDEX IF NOT EXISTS idx_sessions_seen ON user_sessions(last_seen);
        CREATE TABLE IF NOT EXISTS activity_logs(id INTEGER PRIMARY KEY AUTOINCREMENT,event_time TEXT NOT NULL,username TEXT NOT NULL DEFAULT '',session_id TEXT DEFAULT '',event_type TEXT NOT NULL,detail TEXT DEFAULT '',status TEXT DEFAULT 'success',metadata TEXT DEFAULT '{}');
        CREATE INDEX IF NOT EXISTS idx_activity_user ON activity_logs(username);
        CREATE INDEX IF NOT EXISTS idx_activity_time ON activity_logs(event_time);
        ''')
    migrate_secret_users()

def migrate_secret_users():
    try: items=dict(st.secrets.get('users',{}))
    except Exception: items={}
    stamp=now_iso()
    with get_conn() as c:
        for name,pw in items.items():
            name=str(name).strip()
            if name and pw: c.execute("INSERT OR IGNORE INTO users(username,password_hash,display_name,role,is_active,created_at,updated_at) VALUES(?,?,?,'user',1,?,?)",(name,str(pw),name,stamp,stamp))

def log_event(username,event_type,detail='',status='success',session_id='',metadata=None):
    with get_conn() as c: c.execute('INSERT INTO activity_logs(event_time,username,session_id,event_type,detail,status,metadata) VALUES(?,?,?,?,?,?,?)',(now_iso(),username or '',session_id or '',event_type,detail,status,json.dumps(metadata or {},ensure_ascii=False)))

def create_session(username,ip_address='',user_agent=''):
    sid=secrets.token_urlsafe(24); stamp=now_iso()
    with get_conn() as c: c.execute("INSERT INTO user_sessions(session_id,username,login_at,last_seen,ip_address,user_agent,status) VALUES(?,?,?,?,?,?, 'active')",(sid,username,stamp,stamp,ip_address,user_agent))
    log_event(username,'LOGIN','Login berhasil',session_id=sid,metadata={'ip':ip_address,'user_agent':user_agent}); return sid

def heartbeat(sid):
    if sid:
        with get_conn() as c: c.execute("UPDATE user_sessions SET last_seen=?,status='active' WHERE session_id=? AND logout_at IS NULL",(now_iso(),sid))
def close_session(sid,username=''):
    if sid:
        stamp=now_iso()
        with get_conn() as c: c.execute("UPDATE user_sessions SET logout_at=?,last_seen=?,status='closed' WHERE session_id=?",(stamp,stamp,sid))
        log_event(username,'LOGOUT','Logout',session_id=sid)
def authenticate_user(username,password,verify_password):
    with get_conn() as c: row=c.execute('SELECT password_hash,is_active FROM users WHERE username=?',(username,)).fetchone()
    return bool(row and row['is_active'] and verify_password(password,row['password_hash']))
def add_user(username,password_hash,display_name,role='user'):
    stamp=now_iso()
    with get_conn() as c: c.execute('INSERT INTO users(username,password_hash,display_name,role,is_active,created_at,updated_at) VALUES(?,?,?,?,1,?,?)',(username,password_hash,display_name or username,role,stamp,stamp))
    log_event('superadmin','USER_CREATED',f'Akun {username} dibuat')
def update_user(username,display_name,role,is_active):
    with get_conn() as c: c.execute('UPDATE users SET display_name=?,role=?,is_active=?,updated_at=? WHERE username=?',(display_name,role,int(is_active),now_iso(),username))
    log_event('superadmin','USER_UPDATED',f'Akun {username} diperbarui')
def reset_user_password(username,password_hash):
    with get_conn() as c: c.execute('UPDATE users SET password_hash=?,updated_at=? WHERE username=?',(password_hash,now_iso(),username))
    log_event('superadmin','PASSWORD_RESET',f'Password akun {username} direset')
def delete_user(username):
    with get_conn() as c: c.execute('DELETE FROM users WHERE username=?',(username,))
    log_event('superadmin','USER_DELETED',f'Akun {username} dihapus')
def record_question(username,sid,question,status='success',metadata=None): log_event(username,'AI_QUERY',question[:2000],status,sid,metadata)
def query_df(sql,params=()):
    import pandas as pd
    with get_conn() as c: return pd.read_sql_query(sql,c,params=params)
def summary():
    with get_conn() as c:
        n=c.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        logins=c.execute("SELECT COUNT(*) FROM user_sessions WHERE date(login_at)=date('now','localtime')").fetchone()[0]
        queries=c.execute("SELECT COUNT(*) FROM activity_logs WHERE event_type='AI_QUERY' AND date(event_time)=date('now','localtime')").fetchone()[0]
        online=c.execute("SELECT COUNT(DISTINCT username) FROM user_sessions WHERE logout_at IS NULL AND datetime(last_seen)>=datetime('now','localtime',?)",(f'-{ONLINE_SECONDS} seconds',)).fetchone()[0]
    return {'users':n,'sessions_today':logins,'queries_today':queries,'online':online}
def get_active_sessions(): return query_df("SELECT username,login_at,last_seen,ip_address,user_agent,session_id FROM user_sessions WHERE logout_at IS NULL AND datetime(last_seen)>=datetime('now','localtime',?) ORDER BY last_seen DESC",(f'-{ONLINE_SECONDS} seconds',))
def user_statistics(): return query_df("""SELECT u.username,u.display_name,u.role,u.is_active,COUNT(DISTINCT s.session_id) total_logins,COUNT(DISTINCT CASE WHEN a.event_type='AI_QUERY' THEN a.id END) total_questions,MAX(s.login_at) last_login FROM users u LEFT JOIN user_sessions s ON s.username=u.username LEFT JOIN activity_logs a ON a.username=u.username GROUP BY u.username ORDER BY u.username""")
def verify_superadmin(username,password):
    try: accounts=dict(st.secrets.get('superadmins',{}))
    except Exception: accounts={}
    from auth import verify_password
    stored=accounts.get(username)
    return bool(stored and verify_password(password,str(stored)))

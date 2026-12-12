"""Run from a directory containing the G31 application and its supplied tests."""
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import db
import session_manager as sm
from app import app
from test_security import test_all
import test_security
from werkzeug.serving import make_server
from threading import Thread

if not __debug__:
    raise RuntimeError("Run without -O")
with TemporaryDirectory() as tmp:
    db.DB_PATH = str(Path(tmp)/'test.db')
    db.init_db()
    server = make_server('127.0.0.1', 0, app)
    test_security.BASE = f'http://127.0.0.1:{server.server_port}'
    worker = Thread(target=server.serve_forever)
    worker.start()
    con = db.get_db()
    def tasks():
        return list(map(tuple, con.execute('SELECT * FROM tasks ORDER BY id')))
    before = tasks()
    try:
        test_all()
        assert before == tasks()
        assert [r[0] for r in con.execute('SELECT role FROM sessions')] == ['admin']
        print('PASS unchanged task rows and only admin session remains')
    finally:
        server.shutdown()
        worker.join()
        server.server_close()
    c = app.test_client()
    for age,idle,expected in [(1799,1799,200),(1801,1801,302),(14399,1,200),(14401,1,302)]:
        with patch('time.time',return_value=100000):
            sid=sm.create_session(1,'user')
        con.execute('UPDATE sessions SET last_active=? WHERE session_id=?',(100000+age-idle,sid))
        con.commit()
        c.set_cookie('session_id',sid)
        with patch('time.time',return_value=100000+age):
            r=c.get('/tasks')
        left=con.execute('SELECT COUNT(*) FROM sessions WHERE session_id=?',(sid,)).fetchone()[0]
        assert r.status_code==expected and left==int(expected==200)
        assert expected==200 or r.location=='/login'
        print(f'PASS age={age}s idle={idle}s HTTP {expected} rows={left}')
    con.close()

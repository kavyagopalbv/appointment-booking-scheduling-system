"""Run directly with python test_schedule.py. No real appointments are touched."""
import os,sys,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
with tempfile.NamedTemporaryFile(dir='.',suffix='.db',delete=False) as tmp:
    os.environ['TIMEDESK_DB']=tmp.name
import app
app.app.testing=True
student,other,mentor,coach,admin=[app.app.test_client() for _ in range(5)]

def post(c,path,code=302,**data):
    with c.session_transaction() as s:
        data['token']=s['token']
    r=c.post('/'+path,data=data)
    assert r.status_code==code,(path,r.status_code)
    c.get('/')

def rows(sql):
    db=app.connect()
    try:
        return db.execute(sql).fetchall()
    finally:
        db.close()

def active():
    return rows("SELECT * FROM bookings WHERE status='Confirmed'")

try:
    assert student.get('/report.csv').status_code==403
    assert student.post('/login').status_code==403
    for c,name in [(student,'student'),(mentor,'mentor'),(coach,'coach'),(admin,'admin')]:
        assert b'Sign in' in c.get('/').data
        post(c,'login',email=name+'@demo.test',password='Team5Demo!')
        assert b'Appointments' in c.get('/').data
    other.get('/')
    post(other,'register',name='Test',email='test@example.test',password='Testpass5')
    assert len(rows('SELECT * FROM slots'))==56
    post(student,'schedule/publish/0',403)
    post(mentor,'schedule/publish/0',date='2001-01-01',time='10:00')
    post(mentor,'schedule/publish/0',date='2099-01-01',time='10:15')
    assert len(rows('SELECT * FROM slots'))==56
    for _ in range(2):
        post(mentor,'schedule/publish/0',date='2099-01-01',time='10:00')
    assert len(rows('SELECT * FROM slots'))==57
    post(admin,'schedule/remove/57')
    assert len(rows('SELECT * FROM slots'))==56
    post(student,'schedule/book/1',note='Python')
    post(other,'schedule/book/1')
    post(student,'schedule/book/2')
    assert len(active())==1
    assert b'Asha' not in other.get('/report.csv').data
    assert b'Asha' in mentor.get('/report.csv').data and b'Asha' not in coach.get('/report.csv').data
    post(other,'schedule/cancel/1',403)
    post(coach,'schedule/cancel/1',403)
    post(mentor,'schedule/complete/1')
    post(other,'schedule/book/3')
    post(student,'schedule/move/1',slot=3)
    assert rows('SELECT slot FROM bookings WHERE id=1')[0][0]==1
    post(student,'schedule/move/1',slot=5)
    assert rows('SELECT slot FROM bookings WHERE id=1')[0][0]==5
    post(student,'schedule/cancel/1')
    post(other,'schedule/book/5')
    assert len(active())==2
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda c:post(c,'schedule/book/7'),[student,other]))
    assert len(rows('SELECT * FROM bookings WHERE slot=7'))==1
    app.now=lambda:'2100-01-01 10:00'
    post(mentor,'schedule/complete/2')
    post(admin,'schedule/missed/3')
    assert b'Completed' in other.get('/report.csv').data and b'No-show' in other.get('/report.csv').data
    post(student,'logout')
    assert student.get('/report.csv').status_code==403
    print('All scheduling, conflict, access, page and CSV checks passed.')
finally:
    os.unlink(tmp.name)

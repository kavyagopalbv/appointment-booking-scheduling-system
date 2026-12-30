"""TimeDesk — local mentoring appointments, all times in IST."""
import csv, io, os, sqlite3, secrets, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from flask import Flask, request, session, g, abort, redirect, flash, render_template, Response
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config.update(SECRET_KEY=secrets.token_hex(32), SESSION_COOKIE_SAMESITE='Strict',
                  MAX_CONTENT_LENGTH=32000)
DB = os.getenv('TIMEDESK_DB', str(Path(__file__).with_name('schedule.db')))
IST = timezone(timedelta(hours=5, minutes=30))
FMT = '%Y-%m-%d %H:%M'

def now():
    return datetime.now(IST).strftime(FMT)

def connect():
    db = sqlite3.connect(DB,timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def setup():
    db=connect()
    with db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,
          password TEXT,role TEXT,service TEXT);
        CREATE TABLE IF NOT EXISTS slots(id INTEGER PRIMARY KEY,mentor INTEGER REFERENCES users,
          start TEXT,UNIQUE(mentor,start),UNIQUE(id,start));
        CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY,customer INTEGER REFERENCES users,
          slot INTEGER,start TEXT,status TEXT,note TEXT,FOREIGN KEY(slot,start) REFERENCES slots(id,start));
        CREATE UNIQUE INDEX IF NOT EXISTS occupied ON bookings(slot) WHERE status!='Cancelled';
        CREATE UNIQUE INDEX IF NOT EXISTS busy ON bookings(customer,start) WHERE status!='Cancelled';
        """)
        if not db.execute('SELECT 1 FROM users').fetchone():
            for name,login,role,service in [
                ('Asha','student','student',''),('Ravi','mentor','mentor','Python mentoring'),
                ('Maya','coach','mentor','Interview practice'),('Coordinator','admin','admin','')]:
                db.execute('INSERT INTO users VALUES(NULL,?,?,?,?,?)',
                    (name,login+'@demo.test',generate_password_hash('Team5Demo!'),role,service))
            today=datetime.now(IST).date()
            for day in range(1,8):
                for hour in ['10:00','10:30','14:00','16:30']:
                    for mentor in (2,3):
                        db.execute('INSERT INTO slots VALUES(NULL,?,?)',
                            (mentor,str(today+timedelta(days=day))+' '+hour))
    db.close()

setup()

@app.before_request
def begin():
    g.db=connect()
    session.setdefault('token',secrets.token_hex(24))
    g.user=g.db.execute('SELECT * FROM users WHERE id=?',(session.get('uid'),)).fetchone()
    if request.method=='POST':
        if session['token']!=request.form.get('token'):
            abort(403,'Please refresh before submitting.')
        if not g.user and request.path not in ('/login','/register'):
            abort(403)

@app.teardown_request
def close(exc):
    if 'db' in g:
        g.db.close()

def field(key,limit=100,optional=False):
    s=request.form.get(key,'').strip()
    if len(s)>limit or (not optional and not s):
        raise ValueError('Check '+key)
    return s

@app.post('/login')
@app.post('/register')
def login():
    email=request.form.get('email','').lower().strip()
    pw=request.form.get('password','')
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) or len(email)>150 or not 8<=len(pw)<=128:
        flash('Use a valid email and an 8–128 character password.')
        return redirect('/')
    if request.path=='/register':
        try:
            with g.db:
                g.db.execute("INSERT INTO users VALUES(NULL,?,?,?,'student','')",
                    (field('name'),email,generate_password_hash(pw)))
        except (sqlite3.IntegrityError,ValueError):
            flash('Check your name or sign in with your existing email.')
            return redirect('/')
    user=g.db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
    if user and check_password_hash(user['password'],pw):
        session.clear()
        session['uid']=user['id']
    else:
        flash('Incorrect email or password.')
    return redirect('/')

@app.post('/logout')
def logout():
    session.clear()
    return redirect('/')

def schedule():
    scope={'student':'b.customer=?','mentor':'s.mentor=?','admin':'1=1'}[g.user['role']]
    return g.db.execute("""SELECT b.*,u.name student,m.name mentor,m.service,s.mentor mid
        FROM bookings b JOIN slots s ON s.id=b.slot JOIN users u ON u.id=b.customer
        JOIN users m ON m.id=s.mentor WHERE """+scope+' ORDER BY b.start,b.id',
        (g.user['id'],) if '?' in scope else ()).fetchall()

@app.template_filter('pretty')
def pretty(t):
    return datetime.strptime(t,FMT).strftime('%a, %d %b %Y · %I:%M %p')

@app.get('/')
def home():
    if not g.user:
        return render_template('login.html')
    user=g.user
    stamp=now()
    slots=g.db.execute("""SELECT s.*,m.name,m.service FROM slots s JOIN users m ON m.id=s.mentor
        WHERE s.start>? AND NOT EXISTS(SELECT 1 FROM bookings b WHERE b.slot=s.id AND status!='Cancelled')
        AND (?!='mentor' OR s.mentor=?) ORDER BY s.start,m.name""",
        (stamp,user['role'],user['id'])).fetchall()
    bookings=schedule()
    busy={b['start'] for b in bookings if b['status']!='Cancelled'}
    available=[s for s in slots if user['role']!='student' or s['start'] not in busy]
    mentors=g.db.execute("SELECT * FROM users WHERE role='mentor' ORDER BY name").fetchall()
    return render_template('home.html',slots=available,bookings=bookings,mentors=mentors,
        stamp=stamp,upcoming=sum(b['status']=='Confirmed' and b['start']>stamp for b in bookings),
        done=sum(b['status']=='Completed' for b in bookings))

def publish():
    if g.user['role']=='student':
        abort(403)
    mentor=g.user['id'] if g.user['role']=='mentor' else field('mentor')
    if not g.db.execute("SELECT 1 FROM users WHERE id=? AND role='mentor'",(mentor,)).fetchone():
        abort(400)
    try:
        start=datetime.strptime(field('date')+' '+field('time'),FMT)
    except ValueError:
        raise ValueError('Choose a date and time.')
    if start.minute not in (0,30) or start.strftime(FMT)<=now():
        raise ValueError('Choose a future slot on the hour or half hour.')
    g.db.execute('INSERT INTO slots VALUES(NULL,?,?)',(mentor,start.strftime(FMT)))
    return 'Slot published.'

def change(action,ident):
    uid,role=g.user['id'],g.user['role']
    if action=='publish':
        return publish()
    if action=='remove':
        if role=='student':
            abort(403)
        if not g.db.execute("""DELETE FROM slots WHERE id=? AND start>? AND (mentor=? OR ?='admin')
            AND NOT EXISTS(SELECT 1 FROM bookings WHERE slot=?)""",(ident,now(),uid,role,ident)).rowcount:
            raise ValueError('Only unused future slots can be removed. Slots with booking history are retained.')
        return 'Slot removed.'
    if action=='book':
        if role!='student':
            abort(403)
        target=ident
    else:
        b=g.db.execute("""SELECT b.*,s.mentor FROM bookings b JOIN slots s ON b.slot=s.id
                          WHERE b.id=?""",(ident,)).fetchone()
        if not b or (role=='student' and uid!=b['customer']) or (role=='mentor' and uid!=b['mentor']):
            abort(403)
        if b['status']!='Confirmed':
            raise ValueError('This appointment is already closed.')
        if action in ('complete','missed'):
            if role=='student':
                abort(403)
            if b['start']>now():
                raise ValueError('Wait until the appointment starts.')
            status='Completed' if action=='complete' else 'No-show'
            g.db.execute('UPDATE bookings SET status=? WHERE id=?',(status,ident))
            return 'Marked '+status+'.'
        if b['start']<=now():
            raise ValueError('Only future appointments can be changed.')
        if action=='cancel':
            g.db.execute("UPDATE bookings SET status='Cancelled' WHERE id=?",(ident,))
            return 'Cancelled. The slot is available again.'
        if action!='move' or role!='student':
            abort(403)
        target=field('slot')
    slot=g.db.execute('SELECT * FROM slots WHERE id=? AND start>?',(target,now())).fetchone()
    if not slot:
        raise ValueError('Choose a future slot.')
    if action=='book':
        g.db.execute("INSERT INTO bookings VALUES(NULL,?,?,?,'Confirmed',?)",
                     (uid,target,slot['start'],field('note',250,True)))
        return 'Appointment confirmed.'
    if slot['mentor']!=b['mentor'] or slot['id']==b['slot']:
        raise ValueError('Choose another time with the same mentor.')
    g.db.execute('UPDATE bookings SET slot=?,start=? WHERE id=?',(target,slot['start'],ident))
    return 'Appointment rescheduled.'

@app.post('/schedule/<action>/<int:ident>')
def save(action,ident):
    try:
        with g.db:
            g.db.execute('BEGIN IMMEDIATE')
            msg=change(action,ident)
    except sqlite3.IntegrityError:
        msg='Time conflict. No changes saved.'
    except ValueError as e:
        msg=str(e)
    flash(msg)
    return redirect('/#appointments' if action in ('book','move','cancel','complete','missed') else '/#slots')

@app.get('/report.csv')
def report():
    if not g.user:
        abort(403)
    out=io.StringIO()
    writer=csv.writer(out)
    writer.writerow(['ID','Start IST','Student','Mentor','Service','Status'])
    for b in schedule():
        row=[str(b[k]) for k in ('id','start','student','mentor','service','status')]
        writer.writerow(["'"+v if v.lstrip().startswith(('=','+','-','@')) else v for v in row])
    return Response('\ufeff'+out.getvalue(),mimetype='text/csv',
                    headers={'Content-Disposition':'attachment; filename=appointments.csv'})

if __name__=='__main__':
    app.run(host='127.0.0.1',port=8005)

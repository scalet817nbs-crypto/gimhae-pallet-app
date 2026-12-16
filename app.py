from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from datetime import datetime, date
import sqlite3, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DATABASE_PATH', os.path.join(BASE_DIR, 'pallets.db'))
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'gimhae-pallet-local-key')

OFFICES = [
    '장유우체국', '한림우체국', '삼안동우체국', '삼방동우체국', '활천동우체국',
    '연지우체국', '부원동우체국', '외동우체국', '구산동우체국', '삼계동우체국',
    '삼문우체국', '율하우체국', '대동우체국', '상동우체국', '진례우체국',
    '주촌우체국', '생림우체국', '김해수로취급국', '김해어방취급국',
    '김해인제대학교취급국', '김해동광취급국', '김해남산취급국'
]

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            office TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            created_at TEXT NOT NULL
        )''')

@app.route('/')
def index():
    today = date.today().isoformat()
    with db() as conn:
        rows = conn.execute('''SELECT office, SUM(quantity) AS total, COUNT(*) AS entries,
                              MAX(created_at) AS latest
                              FROM entries WHERE substr(created_at,1,10)=?
                              GROUP BY office ORDER BY office''', (today,)).fetchall()
        grand_total = conn.execute('SELECT COALESCE(SUM(quantity),0) FROM entries WHERE substr(created_at,1,10)=?', (today,)).fetchone()[0]
        recent = conn.execute('''SELECT office, quantity, created_at FROM entries
                                 WHERE substr(created_at,1,10)=? ORDER BY id DESC LIMIT 12''', (today,)).fetchall()
    totals = {r['office']: r['total'] for r in rows}
    return render_template('index.html', offices=OFFICES, totals=totals, grand_total=grand_total,
                           recent=recent, today=today, now=datetime.now().strftime('%Y-%m-%d %H:%M'))

@app.post('/register')
def register():
    office = request.form.get('office', '').strip()
    try:
        quantity = int(request.form.get('quantity', '0'))
    except ValueError:
        quantity = 0
    if office not in OFFICES or quantity < 1:
        flash('관내국과 1개 이상의 수량을 정확히 입력해 주세요.', 'error')
        return redirect(url_for('index'))
    with db() as conn:
        conn.execute('INSERT INTO entries (office, quantity, created_at) VALUES (?,?,?)',
                     (office, quantity, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    flash(f'{office} 파렛트 {quantity}개 등록 완료', 'success')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    selected = request.args.get('date') or date.today().isoformat()
    with db() as conn:
        rows = conn.execute('''SELECT office, COALESCE(SUM(quantity),0) AS total, COUNT(*) AS entries
                              FROM entries WHERE substr(created_at,1,10)=?
                              GROUP BY office ORDER BY office''', (selected,)).fetchall()
        records = conn.execute('''SELECT office, quantity, created_at FROM entries
                                  WHERE substr(created_at,1,10)=? ORDER BY id DESC''', (selected,)).fetchall()
    totals = {r['office']: r['total'] for r in rows}
    grand_total = sum(totals.values())
    return render_template('dashboard.html', offices=OFFICES, totals=totals, records=records,
                           grand_total=grand_total, selected=selected)

@app.route('/api/today')
def api_today():
    today = date.today().isoformat()
    with db() as conn:
        rows = conn.execute('''SELECT office, SUM(quantity) AS total FROM entries
                               WHERE substr(created_at,1,10)=? GROUP BY office''', (today,)).fetchall()
        grand = conn.execute('SELECT COALESCE(SUM(quantity),0) FROM entries WHERE substr(created_at,1,10)=?', (today,)).fetchone()[0]
    return jsonify({'date': today, 'totals': {r['office']: r['total'] for r in rows}, 'grand_total': grand})

@app.route('/manifest.json')
def manifest():
    return jsonify({'name':'김해우체국 파렛트 발송관리','short_name':'파렛트 관리','start_url':'/','display':'standalone','background_color':'#f4f7fb','theme_color':'#174ea6','icons':[]})

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=False)
else:
    init_db()

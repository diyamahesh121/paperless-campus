
import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
DB_PATH = os.path.join(INSTANCE_DIR, 'paperless.db')
UPLOAD_ROOT = os.path.join(BASE_DIR, 'data')
QUESTION_DIR = os.path.join(UPLOAD_ROOT, 'question_papers')
LIBRARY_DIR = os.path.join(UPLOAD_ROOT, 'library')
ASSIGN_DIR = os.path.join(UPLOAD_ROOT, 'assignments')

ALLOWED_EXTENSIONS = {'pdf','doc','docx','txt','png','jpg','jpeg'}

app = Flask(__name__, instance_path=INSTANCE_DIR, instance_relative_config=True)
app.config['SECRET_KEY'] = 'dev-secret-change-this'  # For demo only
app.config['UPLOAD_FOLDER'] = UPLOAD_ROOT

os.makedirs(INSTANCE_DIR, exist_ok=True)
for d in [QUESTION_DIR, LIBRARY_DIR, ASSIGN_DIR]:
    os.makedirs(d, exist_ok=True)

# ---- DB helpers ----

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    if not os.path.exists(DB_PATH):
        conn = get_db()
        with open(os.path.join(BASE_DIR, 'schema.sql'), 'r', encoding='utf-8') as f:
            sql = f.read()
        # inject password hashes
        admin_hash = generate_password_hash('admin123')
        teacher_hash = generate_password_hash('teacher123')
        student_hash = generate_password_hash('student123')
        sql = sql.replace('{ADMIN_HASH}', admin_hash).replace('{TEACHER_HASH}', teacher_hash).replace('{STUDENT_HASH}', student_hash)
        conn.executescript(sql)
        conn.commit()
        conn.close()


@app.before_request
def before():
    init_db()

# ---- Auth ----
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        conn = get_db()
        cur = conn.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cur.fetchone()
        conn.close()
        if user and check_password_hash(user['password_hash'], password):
            session['user'] = dict(id=user['id'], name=user['name'], email=user['email'], role=user['role'])
            flash('Welcome, ' + user['name'])
            return redirect(url_for('dashboard'))
        flash('Invalid credentials', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out.')
    return redirect(url_for('index'))


# ---- Utils ----

def login_required(role=None):
    def decorator(fn):
        from functools import wraps
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = session.get('user')
            if not user:
                return redirect(url_for('login'))
            if role and user['role'] != role:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

# ---- Core pages ----
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/dashboard')
@login_required()
def dashboard():
    user = session['user']
    if user['role'] == 'student':
        return render_template('dashboard_student.html', user=user)
    elif user['role'] == 'teacher':
        return render_template('dashboard_teacher.html', user=user)
    else:
        return render_template('dashboard_admin.html', user=user)

# ---- Requests to admin ----
@app.route('/requests', methods=['GET','POST'])
@login_required()
def requests_page():
    user = session['user']
    conn = get_db()
    if request.method == 'POST':
        subject = request.form.get('subject','').strip()
        body = request.form.get('body','').strip()
        if not subject or not body:
            flash('Subject and body are required.', 'error')
        else:
            conn.execute('INSERT INTO requests (user_id, subject, body) VALUES (?,?,?)', (user['id'], subject, body))
            conn.commit()
            flash('Request submitted.')
    # show user's own requests; admin sees all
    if user['role'] == 'admin':
        cur = conn.execute('SELECT r.*, u.name AS user_name FROM requests r JOIN users u ON r.user_id=u.id ORDER BY r.created_at DESC')
    else:
        cur = conn.execute('SELECT r.* FROM requests r WHERE user_id=? ORDER BY r.created_at DESC', (user['id'],))
    items = cur.fetchall()
    conn.close()
    return render_template('request_form.html', user=user, items=items)

@app.route('/requests/<int:req_id>/status', methods=['POST'])
@login_required('admin')
def update_request_status(req_id):
    status = request.form.get('status','open')
    conn = get_db()
    conn.execute('UPDATE requests SET status=? WHERE id=?', (status, req_id))
    conn.commit()
    conn.close()
    flash('Status updated.')
    return redirect(url_for('requests_page'))

# ---- Appointments ----
@app.route('/appointments', methods=['GET','POST'])
@login_required()
def appointments_page():
    user = session['user']
    conn = get_db()
    if request.method == 'POST':
        role = request.form.get('role')
        slot_id = request.form.get('slot_id')
        if role not in ('admin','teacher'):
            flash('Invalid role', 'error')
        else:
            # fetch slot
            cur = conn.execute('SELECT * FROM availability_slots WHERE id=? AND role=? AND is_booked=0', (slot_id, role))
            slot = cur.fetchone()
            if not slot:
                flash('Slot not available', 'error')
            else:
                conn.execute('UPDATE availability_slots SET is_booked=1 WHERE id=?', (slot['id'],))
                conn.execute('INSERT INTO appointments (requester_id, approver_id, role, date, start_time, end_time) VALUES (?,?,?,?,?,?)',
                             (user['id'], slot['owner_id'], role, slot['date'], slot['start_time'], slot['end_time']))
                conn.commit()
                flash('Appointment booked.')
    # available slots
    cur_admin = conn.execute("SELECT s.*, u.name AS owner_name FROM availability_slots s JOIN users u ON s.owner_id=u.id WHERE s.role='admin' AND s.is_booked=0 ORDER BY date, start_time")
    cur_teacher = conn.execute("SELECT s.*, u.name AS owner_name FROM availability_slots s JOIN users u ON s.owner_id=u.id WHERE s.role='teacher' AND s.is_booked=0 ORDER BY date, start_time")
    admin_slots = cur_admin.fetchall()
    teacher_slots = cur_teacher.fetchall()
    # user's appointments
    if user['role'] == 'admin':
        my_appts = conn.execute("SELECT a.*, u.name AS requester_name FROM appointments a JOIN users u ON a.requester_id=u.id WHERE a.approver_id=? ORDER BY a.created_at DESC", (user['id'],)).fetchall()
    elif user['role'] == 'teacher':
        my_appts = conn.execute("SELECT a.*, u.name AS requester_name FROM appointments a JOIN users u ON a.requester_id=u.id WHERE a.approver_id=? ORDER BY a.created_at DESC", (user['id'],)).fetchall()
    else:
        my_appts = conn.execute("SELECT a.*, u.name AS approver_name FROM appointments a JOIN users u ON a.approver_id=u.id WHERE a.requester_id=? ORDER BY a.created_at DESC", (user['id'],)).fetchall()
    conn.close()
    return render_template('appointments.html', user=user, admin_slots=admin_slots, teacher_slots=teacher_slots, my_appts=my_appts)

@app.route('/appointments/<int:appt_id>/status', methods=['POST'])
@login_required()
def set_appt_status(appt_id):
    user = session['user']
    status = request.form.get('status','booked')
    conn = get_db()
    # only approver can update status, or requester cancel
    appt = conn.execute('SELECT * FROM appointments WHERE id=?', (appt_id,)).fetchone()
    if not appt:
        conn.close(); abort(404)
    if user['id'] == appt['approver_id'] or (status=='cancelled' and user['id']==appt['requester_id']):
        conn.execute('UPDATE appointments SET status=? WHERE id=?', (status, appt_id))
        conn.commit()
        flash('Appointment status updated.')
    else:
        flash('Not authorized.', 'error')
    conn.close()
    return redirect(url_for('appointments_page'))

# ---- Question Papers ----
@app.route('/question-papers', methods=['GET','POST'])
@login_required()
def question_papers():
    user = session['user']
    conn = get_db()
    if request.method == 'POST':
        if user['role'] not in ('teacher','admin'):
            flash('Only teachers or admins can upload.', 'error')
        else:
            title = request.form.get('title','').strip()
            subject = request.form.get('subject','').strip()
            year = request.form.get('year','').strip()
            file = request.files.get('file')
            if not title or not subject or not year or not file:
                flash('All fields required.', 'error')
            elif not allowed_file(file.filename):
                flash('Invalid file type.', 'error')
            else:
                filename = secure_filename(file.filename)
                path = os.path.join(QUESTION_DIR, filename)
                file.save(path)
                conn.execute('INSERT INTO question_papers (title, subject, year, file_path, uploaded_by) VALUES (?,?,?,?,?)',
                             (title, subject, int(year), os.path.relpath(path, BASE_DIR), user['id']))
                conn.commit()
                flash('Question paper uploaded.')
    items = conn.execute('SELECT qp.*, u.name AS uploader_name FROM question_papers qp LEFT JOIN users u ON qp.uploaded_by=u.id ORDER BY qp.uploaded_at DESC').fetchall()
    conn.close()
    return render_template('question_papers.html', user=user, items=items)

# ---- Digital Library ----
@app.route('/library', methods=['GET','POST'])
@login_required()
def library():
    user = session['user']
    conn = get_db()
    if request.method == 'POST':
        if user['role'] not in ('teacher','admin'):
            flash('Only teachers or admins can upload.', 'error')
        else:
            title = request.form.get('title','').strip()
            category = request.form.get('category','').strip()
            file = request.files.get('file')
            if not title or not category or not file:
                flash('All fields required.', 'error')
            elif not allowed_file(file.filename):
                flash('Invalid file type.', 'error')
            else:
                filename = secure_filename(file.filename)
                path = os.path.join(LIBRARY_DIR, filename)
                file.save(path)
                conn.execute('INSERT INTO library_items (title, category, file_path, uploaded_by) VALUES (?,?,?,?)',
                             (title, category, os.path.relpath(path, BASE_DIR), user['id']))
                conn.commit()
                flash('Library item uploaded.')
    items = conn.execute('SELECT li.*, u.name AS uploader_name FROM library_items li LEFT JOIN users u ON li.uploaded_by=u.id ORDER BY li.uploaded_at DESC').fetchall()
    conn.close()
    return render_template('library.html', user=user, items=items)

# ---- Assignments ----
@app.route('/assignments', methods=['GET','POST'])
@login_required()
def assignments():
    user = session['user']
    conn = get_db()
    if request.method == 'POST':
        if user['role'] != 'student':
            flash('Only students can submit.', 'error')
        else:
            title = request.form.get('title','').strip()
            course = request.form.get('course','').strip()
            description = request.form.get('description','').strip()
            due_date = request.form.get('due_date','').strip()
            file = request.files.get('file')
            if not title or not course or not file:
                flash('Title, course, file are required.', 'error')
            elif not allowed_file(file.filename):
                flash('Invalid file type.', 'error')
            else:
                filename = secure_filename(file.filename)
                path = os.path.join(ASSIGN_DIR, f"student_{user['id']}_" + filename)
                file.save(path)
                conn.execute('INSERT INTO assignments (title, course, description, due_date, student_id, file_path) VALUES (?,?,?,?,?,?)',
                             (title, course, description, due_date, user['id'], os.path.relpath(path, BASE_DIR)))
                conn.commit()
                flash('Assignment submitted.')
    if user['role'] in ('teacher','admin'):
        items = conn.execute('SELECT a.*, u.name AS student_name FROM assignments a JOIN users u ON a.student_id=u.id ORDER BY a.submitted_at DESC').fetchall()
    else:
        items = conn.execute('SELECT a.* FROM assignments a WHERE student_id=? ORDER BY a.submitted_at DESC', (user['id'],)).fetchall()
    conn.close()
    return render_template('assignments.html', user=user, items=items)

@app.route('/assignments/<int:aid>/evaluate', methods=['GET','POST'])
@login_required('teacher')
def evaluate_assignment(aid):
    conn = get_db()
    item = conn.execute('SELECT a.*, u.name AS student_name FROM assignments a JOIN users u ON a.student_id=u.id WHERE a.id=?', (aid,)).fetchone()
    if not item:
        conn.close(); abort(404)
    if request.method == 'POST':
        score = request.form.get('score','').strip()
        feedback = request.form.get('feedback','').strip()
        try:
            score_int = int(score)
            if not (0 <= score_int <= 100):
                raise ValueError('Score range 0-100')
        except Exception:
            flash('Score must be an integer 0-100.', 'error')
        else:
            user = session['user']
            conn.execute('UPDATE assignments SET score=?, feedback=?, evaluated_by=?, evaluated_at=CURRENT_TIMESTAMP WHERE id=?',
                         (score_int, feedback, user['id'], aid))
            conn.commit()
            flash('Assignment evaluated.')
            conn.close()
            return redirect(url_for('assignments'))
    conn.close()
    return render_template('evaluate_assignment.html', item=item)

# ---- File serving ----
@app.route('/files/<path:relpath>')
@login_required()
def files(relpath):
    # relpath relative to BASE_DIR
    path = os.path.join(BASE_DIR, relpath)
    directory = os.path.dirname(path)
    filename = os.path.basename(path)
    if not os.path.exists(path):
        abort(404)
    return send_from_directory(directory, filename)

# ---- Run ----
if __name__ == '__main__':
    app.run(debug=True)

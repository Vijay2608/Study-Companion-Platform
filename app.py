from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import os
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'studysecret'
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt', 'jpg', 'png'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     username
                     TEXT
                     UNIQUE,
                     password
                     TEXT
                 )''')
    c.execute('''CREATE TABLE IF NOT EXISTS tasks
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     title
                     TEXT,
                     due_date
                     TEXT,
                     is_done
                     INTEGER
                     DEFAULT
                     0,
                     user_id
                     INTEGER
                 )''')
    c.execute('''CREATE TABLE IF NOT EXISTS files
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     filename
                     TEXT,
                     due_date
                     TEXT,
                     is_done
                     INTEGER
                     DEFAULT
                     0,
                     user_id
                     INTEGER
                 )''')
    conn.commit()
    conn.close()


init_db()


@app.route('/')
def index():
    session.clear()
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            flash('Registered successfully!')
            return redirect(url_for('login'))
        except:
            flash('Username exists!')
        conn.close()
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        uname = request.form['username']
        pwd = request.form['password']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=?", (uname,))
        user = c.fetchone()
        if user and check_password_hash(user[2], pwd):
            session['user_id'] = user[0]
            session['username'] = uname
            return redirect(url_for('dashboard'))
        flash('Invalid credentials!')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out.')
    return redirect(url_for('index'))


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    if request.method == 'POST':
        if 'task' in request.form:
            task = request.form['task']
            due_date = request.form.get('due_date')
            if task:
                c.execute("INSERT INTO tasks (title, due_date, user_id) VALUES (?, ?, ?)",
                          (task, due_date, session['user_id']))
                conn.commit()
        elif 'file' in request.files:
            file = request.files['file']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                due_date = request.form.get('file_due_date')
                c.execute("INSERT INTO files (filename, due_date, user_id) VALUES (?, ?, ?)",
                          (filename, due_date, session['user_id']))
                conn.commit()

    c.execute("SELECT id, title, due_date FROM tasks WHERE user_id=? AND is_done=0 ORDER BY due_date",
              (session['user_id'],))
    tasks = c.fetchall()

    c.execute("SELECT id, filename, due_date FROM files WHERE user_id=? AND is_done=0 ORDER BY due_date",
              (session['user_id'],))
    files = c.fetchall()

    c.execute("SELECT id, title, due_date FROM tasks WHERE user_id=? AND is_done=1", (session['user_id'],))
    done_tasks = c.fetchall()

    c.execute("SELECT id, filename, due_date FROM files WHERE user_id=? AND is_done=1", (session['user_id'],))
    done_files = c.fetchall()

    conn.close()
    return render_template('dashboard.html',
                           tasks=tasks,
                           files=files,
                           done_tasks=done_tasks,
                           done_files=done_files)


@app.route('/mark_done', methods=['POST'])
def mark_done():
    data = request.get_json()
    item_type = data['type']
    item_id = data['id']

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    if item_type == 'task':
        c.execute("UPDATE tasks SET is_done=1 WHERE id=?", (item_id,))
    elif item_type == 'file':
        c.execute("UPDATE files SET is_done=1 WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})


if __name__ == '__main__':
    app.run(debug=True)
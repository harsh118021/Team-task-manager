from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
from db import mysql

app = Flask(__name__)
app.secret_key = "secret123"

# MySQL Config
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '1234'
app.config['MYSQL_DB'] = 'task_manager'

mysql.init_app(app)

# ---------------- AUTH ---------------- #

@app.route('/')
def home():
    return redirect('/login')

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        role = request.form['role']

        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO users(name,email,password,role) VALUES(%s,%s,%s,%s)",
                    (name,email,password,role))
        mysql.connection.commit()
        return redirect('/login')

    return render_template('signup.html')


@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()

        if user and check_password_hash(user[3], password):
            session['user_id'] = user[0]
            session['role'] = user[4]
            return redirect('/dashboard')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ---------------- DASHBOARD ---------------- #

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()

    # Fetch tasks
    if session['role'] == 'admin':
        cur.execute("SELECT * FROM tasks")
    else:
        cur.execute("SELECT * FROM tasks WHERE assigned_to=%s", (session['user_id'],))

    tasks = cur.fetchall()

    # 🔥 ADD THIS PART
    completed = sum(1 for t in tasks if t[5] == 'done')
    pending = sum(1 for t in tasks if t[5] == 'pending')

    # Fetch users
    cur.execute("SELECT id, name FROM users")
    users = cur.fetchall()

    # Fetch projects
    cur.execute("SELECT id, name FROM projects")
    projects = cur.fetchall()

    return render_template(
        'dashboard.html',
        tasks=tasks,
        users=users,
        projects=projects,
        completed=completed,
        pending=pending
    )

# ---------------- PROJECT ---------------- #

@app.route('/create_project', methods=['POST'])
def create_project():
    if session['role'] != 'admin':
        return "Unauthorized"

    name = request.form['name']
    desc = request.form['desc']

    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO projects(name,description,created_by) VALUES(%s,%s,%s)",
                (name,desc,session['user_id']))
    mysql.connection.commit()

    return redirect('/dashboard')


# ---------------- TASK ---------------- #

@app.route('/create_task', methods=['POST'])
def create_task():
    title = request.form['title']
    desc = request.form['desc']
    assigned_to = request.form['assigned_to']
    project_id = request.form['project_id']

    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO tasks(title,description,assigned_to,project_id,status)
        VALUES(%s,%s,%s,%s,%s)
    """, (title,desc,assigned_to,project_id,"pending"))

    mysql.connection.commit()
    return redirect('/dashboard')


@app.route('/update_task/<int:id>', methods=['POST'])
def update_task(id):
    status = request.form['status']

    cur = mysql.connection.cursor()
    cur.execute("UPDATE tasks SET status=%s WHERE id=%s", (status,id))
    mysql.connection.commit()

    return redirect('/dashboard')


# ---------------- RUN ---------------- #

if __name__ == "__main__":
    import os

app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
    
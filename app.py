from flask import Flask, render_template, redirect, url_for, request, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "super_blog_flask"

# ---------------- CONEXIÓN BD ----------------
def get_db():
    conn = sqlite3.connect("blog.db")
    conn.row_factory = sqlite3.Row
    return conn

# ---------------- CREAR TABLAS ----------------
def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
        """)
init_db()

# ---------------- RUTAS ----------------

@app.route('/')
def index():
    """Página principal: muestra todos los posts"""
    conn = get_db()
    posts = conn.execute("""
        SELECT posts.*, users.username AS author
        FROM posts
        JOIN users ON posts.user_id = users.id
        ORDER BY posts.created_at DESC
    """).fetchall()
    return render_template('index.html', posts=posts)

# -------- REGISTRO --------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if not username or not password:
            flash("Todos los campos son requeridos", "danger")
            return redirect(url_for('register'))
        hash_pw = generate_password_hash(password)
        try:
            conn = get_db()
            conn.execute("INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                         (username, hash_pw, datetime.now()))
            conn.commit()
            flash("Registro exitoso 🎉 ¡Ahora inicia sesión!", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("El usuario ya existe 😕", "danger")
    return render_template('register.html')

# -------- LOGIN --------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f"Bienvenido, {user['username']} 👋", "success")
            return redirect(url_for('dashboard'))
        flash("Usuario o contraseña incorrectos ⚠️", "danger")
    return render_template('login.html')

# -------- LOGOUT --------
@app.route('/logout')
def logout():
    session.clear()
    flash("Sesión cerrada correctamente 👋", "info")
    return redirect(url_for('index'))

# -------- DASHBOARD --------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    posts = conn.execute("SELECT * FROM posts WHERE user_id = ? ORDER BY created_at DESC",
                         (session['user_id'],)).fetchall()
    return render_template('dashboard.html', posts=posts)

# -------- NUEVO POST --------
@app.route('/post/new', methods=['GET', 'POST'])
def new_post():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        conn = get_db()
        conn.execute("INSERT INTO posts (title, content, user_id, created_at) VALUES (?, ?, ?, ?)",
                     (title, content, session['user_id'], datetime.now()))
        conn.commit()
        flash("Post publicado correctamente ✅", "success")
        return redirect(url_for('dashboard'))
    return render_template('post_form.html', action="Nuevo Post")

# -------- EDITAR POST --------
@app.route('/post/edit/<int:id>', methods=['GET', 'POST'])
def edit_post(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id=? AND user_id=?", (id, session['user_id'])).fetchone()
    if not post:
        flash("No puedes editar este post 🚫", "danger")
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        conn.execute("UPDATE posts SET title=?, content=? WHERE id=?", (title, content, id))
        conn.commit()
        flash("Post actualizado correctamente ✏️", "success")
        return redirect(url_for('dashboard'))
    return render_template('post_form.html', action="Editar Post", post=post)

# -------- ELIMINAR POST --------
@app.route('/post/delete/<int:id>')
def delete_post(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    conn.execute("DELETE FROM posts WHERE id=? AND user_id=?", (id, session['user_id']))
    conn.commit()
    flash("Post eliminado 🗑️", "info")
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)

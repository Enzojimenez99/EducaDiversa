from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Troque por algo mais seguro em produção

# Conexão com SQLite
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

# Criar tabela de usuários
def create_table():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            senha TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

create_table()

# Criar tabela de contribuições
def create_contrib_table():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS contribuicoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            desafio_id INTEGER NOT NULL,
            conteudo TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    conn.commit()
    conn.close()

create_contrib_table()

# Rota login
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user['senha'], senha):
            session['user_id'] = user['id']
            session['user_name'] = user['nome']
            return redirect(url_for('home'))
        else:
            flash('Email ou senha incorretos', 'danger')
            return redirect(url_for('login'))
    return render_template('login.html')

# Rota cadastro
@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        senha = request.form['senha']
        hashed_password = generate_password_hash(senha, method='pbkdf2:sha256')

        try:
            conn = get_db_connection()
            conn.execute('INSERT INTO users (nome, email, senha) VALUES (?, ?, ?)',
                         (nome, email, hashed_password))
            conn.commit()
            conn.close()
            flash('Cadastro realizado com sucesso! Faça login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email já cadastrado.', 'danger')
            return redirect(url_for('cadastro'))

    return render_template('cadastro.html')

# Tela principal após login
@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_name = session['user_name']
    return render_template('home.html', user_name=user_name)

# Tela Explorar Desafios
@app.route('/explorar')
def explorar():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_name = session['user_name']

    # Lista de desafios
    desafios = [
        {"id": 1, "titulo": "Diversidade e Inclusão", "imagem": "pessoas.jpg"},
        {"id": 2, "titulo": "História do Movimento Negro", "imagem": "movimento.jpg"},
        {"id": 3, "titulo": "Combate ao Preconceito", "imagem": "preconceito.jpg"}
    ]

    # Filtro de pesquisa
    query = request.args.get('q', '').lower()
    if query:
        desafios = [d for d in desafios if query in d['titulo'].lower()]

    # Buscar contribuições do banco
    conn = get_db_connection()
    for d in desafios:
        d['contribuicoes'] = [row['conteudo'] for row in conn.execute(
            'SELECT conteudo FROM contribuicoes WHERE desafio_id = ?', (d['id'],)
        ).fetchall()]
    conn.close()

    return render_template('explorar.html', user_name=user_name, desafios=desafios, query=query)

# Rota para enviar contribuição
@app.route('/contribuir', methods=['POST'])
def contribuir():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    desafio_id = request.form['desafio_id']
    conteudo = request.form['contribuicao']

    conn = get_db_connection()
    conn.execute('INSERT INTO contribuicoes (user_id, desafio_id, conteudo) VALUES (?, ?, ?)',
                 (user_id, desafio_id, conteudo))
    conn.commit()
    conn.close()

    flash('Contribuição enviada com sucesso!', 'success')
    return redirect(url_for('explorar'))

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)

import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = 'senha_hugo_wendell' 

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  
    'database': 'db_trabalho3B'
}

def get_db_connection():
    """Cria e retorna uma nova conexão com o banco."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        conn.autocommit = False 
        return conn
    except mysql.connector.Error as err:
        print(f"Erro ao conectar ao MySQL: {err}")
        return None

def handle_db_error(err, redirect_url):
    """Trata erros do banco, capturando o SQLSTATE 45000 dos triggers."""
    if err.sqlstate == '45000':
        flash(err.msg, 'error') 
    elif err.errno == 1451:
        flash("Não é possível excluir este registro pois ele está em uso (ex: livro emprestado).", 'error')
    elif err.errno == 1062:
        flash("Registro duplicado. Verifique se o dado já existe (ex: ISBN ou Email).", 'error')
    else:
        flash(f"Erro no banco de dados: {err}", 'error')
    
    return redirect(redirect_url)

@app.route('/')
def index():
    return render_template('index.html')

# --- AUDITORIA ---
@app.route('/auditoria')
def listar_auditoria():
    conn = get_db_connection()
    if not conn: return "Erro de conexão.", 500
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Auditoria_Logs ORDER BY Data_hora DESC LIMIT 50")
    logs = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('auditoria_lista.html', logs=logs)

# --- AUTORES ---
@app.route('/autores')
def listar_autores():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Autores ORDER BY Nome_autor")
    autores = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('autores_lista.html', autores=autores)

@app.route('/autores/novo', methods=['GET', 'POST'])
def novo_autor():
    if request.method == 'POST':
        conn = get_db_connection()
        try:
            dados = request.form
            cursor = conn.cursor()
            sql = "INSERT INTO Autores (Nome_autor, Nacionalidade, Data_nascimento, Biografia) VALUES (%s, %s, %s, %s)"
            valores = (dados['Nome_autor'], dados['Nacionalidade'] or None, dados['Data_nascimento'] or None, dados['Biografia'] or None)
            cursor.execute(sql, valores)
            conn.commit()
            flash("Autor salvo com sucesso!", "success")
            return redirect(url_for('listar_autores'))
        except mysql.connector.Error as err:
            return handle_db_error(err, url_for('novo_autor'))
        finally:
            conn.close()
    return render_template('autores_form.html', autor=None, titulo="Novo Autor")

@app.route('/autores/editar/<int:id>', methods=['GET', 'POST'])
def editar_autor(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        if request.method == 'POST':
            dados = request.form
            sql = "UPDATE Autores SET Nome_autor=%s, Nacionalidade=%s, Data_nascimento=%s, Biografia=%s WHERE ID_autor=%s"
            valores = (dados['Nome_autor'], dados['Nacionalidade'] or None, dados['Data_nascimento'] or None, dados['Biografia'] or None, id)
            cursor.execute(sql, valores)
            conn.commit()
            return redirect(url_for('listar_autores'))
        
        cursor.execute("SELECT * FROM Autores WHERE ID_autor = %s", (id,))
        autor = cursor.fetchone()
        return render_template('autores_form.html', autor=autor, titulo="Editar Autor")
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_autores'))
    finally:
        conn.close()

@app.route('/autores/excluir/<int:id>', methods=['POST'])
def excluir_autor(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Autores WHERE ID_autor = %s", (id,))
        conn.commit()
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_autores'))
    finally:
        conn.close()
    return redirect(url_for('listar_autores'))

# --- GENEROS ---
@app.route('/generos')
def listar_generos():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Generos ORDER BY Nome_genero")
    generos = cursor.fetchall()
    conn.close()
    return render_template('generos_lista.html', generos=generos)

@app.route('/generos/novo', methods=['GET', 'POST'])
def novo_genero():
    if request.method == 'POST':
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO Generos (Nome_genero) VALUES (%s)", (request.form['Nome_genero'],))
            conn.commit()
            return redirect(url_for('listar_generos'))
        except mysql.connector.Error as err:
            return handle_db_error(err, url_for('novo_genero'))
        finally:
            conn.close()
    return render_template('generos_form.html', genero=None, titulo="Novo Gênero")

@app.route('/generos/editar/<int:id>', methods=['GET', 'POST'])
def editar_genero(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        if request.method == 'POST':
            cursor.execute("UPDATE Generos SET Nome_genero = %s WHERE ID_genero = %s", (request.form['Nome_genero'], id))
            conn.commit()
            return redirect(url_for('listar_generos'))
        cursor.execute("SELECT * FROM Generos WHERE ID_genero = %s", (id,))
        genero = cursor.fetchone()
        return render_template('generos_form.html', genero=genero, titulo="Editar Gênero")
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_generos'))
    finally:
        conn.close()

@app.route('/generos/excluir/<int:id>', methods=['POST'])
def excluir_genero(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Generos WHERE ID_genero = %s", (id,))
        conn.commit()
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_generos'))
    finally:
        conn.close()
    return redirect(url_for('listar_generos'))

# --- EDITORAS ---
@app.route('/editoras')
def listar_editoras():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Editoras ORDER BY Nome_editora")
    r = cursor.fetchall()
    conn.close()
    return render_template('editoras_lista.html', editoras=r)

@app.route('/editoras/novo', methods=['GET', 'POST'])
def nova_editora():
    if request.method == 'POST':
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO Editoras (Nome_editora, Endereco_editora) VALUES (%s, %s)", 
                         (request.form['Nome_editora'], request.form['Endereco_editora']))
            conn.commit()
            return redirect(url_for('listar_editoras'))
        except mysql.connector.Error as err:
            return handle_db_error(err, url_for('nova_editora'))
        finally:
            conn.close()
    return render_template('editoras_form.html', editora=None, titulo="Nova Editora")

@app.route('/editoras/editar/<int:id>', methods=['GET', 'POST'])
def editar_editora(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        if request.method == 'POST':
            cursor.execute("UPDATE Editoras SET Nome_editora=%s, Endereco_editora=%s WHERE ID_editora=%s",
                         (request.form['Nome_editora'], request.form['Endereco_editora'], id))
            conn.commit()
            return redirect(url_for('listar_editoras'))
        cursor.execute("SELECT * FROM Editoras WHERE ID_editora=%s", (id,))
        editora = cursor.fetchone()
        return render_template('editoras_form.html', editora=editora, titulo="Editar Editora")
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_editoras'))
    finally:
        conn.close()

@app.route('/editoras/excluir/<int:id>', methods=['POST'])
def excluir_editora(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Editoras WHERE ID_editora = %s", (id,))
        conn.commit()
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_editoras'))
    finally:
        conn.close()
    return redirect(url_for('listar_editoras'))

# --- USUARIOS ---
@app.route('/usuarios')
def listar_usuarios():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Usuarios ORDER BY Nome_usuario")
    usuarios = cursor.fetchall()
    conn.close()
    return render_template('usuarios_lista.html', usuarios=usuarios)

@app.route('/usuarios/novo', methods=['GET', 'POST'])
def novo_usuario():
    if request.method == 'POST':
        conn = get_db_connection()
        try:
            d = request.form
            cursor = conn.cursor()
            # Data_inscricao e Multa como NULL se vazio, para o TRIGGER trg_gera_ preencher
            sql = "INSERT INTO Usuarios (Nome_usuario, Email, Numero_telefone, Data_inscricao, Multa_atual) VALUES (%s, %s, %s, %s, %s)"
            val = (d['Nome_usuario'], d['Email'] or None, d['Numero_telefone'] or None, d['Data_inscricao'] or None, d['Multa_atual'] or None)
            cursor.execute(sql, val)
            conn.commit()
            flash("Usuário criado (Trigger formatou nome e data).", "success")
            return redirect(url_for('listar_usuarios'))
        except mysql.connector.Error as err:
            return handle_db_error(err, url_for('novo_usuario'))
        finally:
            conn.close()
    return render_template('usuarios_form.html', usuario=None, titulo="Novo Usuário")

@app.route('/usuarios/editar/<int:id>', methods=['GET', 'POST'])
def editar_usuario(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        if request.method == 'POST':
            d = request.form
            sql = "UPDATE Usuarios SET Nome_usuario=%s, Email=%s, Numero_telefone=%s, Data_inscricao=%s, Multa_atual=%s WHERE ID_usuario=%s"
            val = (d['Nome_usuario'], d['Email'] or None, d['Numero_telefone'] or None, d['Data_inscricao'] or None, d['Multa_atual'] or 0, id)
            cursor.execute(sql, val)
            conn.commit()
            return redirect(url_for('listar_usuarios'))
        cursor.execute("SELECT * FROM Usuarios WHERE ID_usuario=%s", (id,))
        usuario = cursor.fetchone()
        return render_template('usuarios_form.html', usuario=usuario, titulo="Editar Usuário")
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_usuarios'))
    finally:
        conn.close()

@app.route('/usuarios/excluir/<int:id>', methods=['POST'])
def excluir_usuario(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Usuarios WHERE ID_usuario = %s", (id,))
        conn.commit()
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_usuarios'))
    finally:
        conn.close()
    return redirect(url_for('listar_usuarios'))

# --- LIVROS ---
@app.route('/livros')
def listar_livros():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = "SELECT L.*, A.Nome_autor, G.Nome_genero, E.Nome_editora FROM Livros L LEFT JOIN Autores A ON L.Autor_id=A.ID_autor LEFT JOIN Generos G ON L.Genero_id=G.ID_genero LEFT JOIN Editoras E ON L.Editora_id=E.ID_editora ORDER BY L.Titulo"
    cursor.execute(sql)
    livros = cursor.fetchall()
    conn.close()
    return render_template('livros_lista.html', livros=livros)

@app.route('/livros/novo', methods=['GET', 'POST'])
def novo_livro():
    conn = get_db_connection()
    if request.method == 'POST':
        try:
            d = request.form
            cursor = conn.cursor()
            sql = "INSERT INTO Livros (Titulo, Autor_id, ISBN, Ano_publicacao, Genero_id, Editora_id, Quantidade_disponivel, Resumo) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
            val = (d['Titulo'], d['Autor_id'] or None, d['ISBN'], d['Ano_publicacao'] or None, d['Genero_id'] or None, d['Editora_id'] or None, d['Quantidade_disponivel'] or 0, d['Resumo'])
            cursor.execute(sql, val)
            conn.commit()
            flash("Livro cadastrado.", "success")
            return redirect(url_for('listar_livros'))
        except mysql.connector.Error as err:
            return handle_db_error(err, url_for('novo_livro'))
        finally:
            conn.close()
    
    # Carregar combos
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Autores ORDER BY Nome_autor"); a = cur.fetchall()
    cur.execute("SELECT * FROM Generos ORDER BY Nome_genero"); g = cur.fetchall()
    cur.execute("SELECT * FROM Editoras ORDER BY Nome_editora"); e = cur.fetchall()
    conn.close()
    return render_template('livros_form.html', livro=None, titulo="Novo Livro", autores=a, generos=g, editoras=e)

@app.route('/livros/editar/<int:id>', methods=['GET', 'POST'])
def editar_livro(id):
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            d = request.form
            cursor = conn.cursor()
            sql = "UPDATE Livros SET Titulo=%s, Autor_id=%s, ISBN=%s, Ano_publicacao=%s, Genero_id=%s, Editora_id=%s, Quantidade_disponivel=%s, Resumo=%s WHERE ID_livro=%s"
            val = (d['Titulo'], d['Autor_id'] or None, d['ISBN'], d['Ano_publicacao'] or None, d['Genero_id'] or None, d['Editora_id'] or None, d['Quantidade_disponivel'], d['Resumo'], id)
            cursor.execute(sql, val)
            conn.commit()
            return redirect(url_for('listar_livros'))
        
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM Livros WHERE ID_livro=%s", (id,))
        livro = cur.fetchone()
        cur.execute("SELECT * FROM Autores ORDER BY Nome_autor"); a = cur.fetchall()
        cur.execute("SELECT * FROM Generos ORDER BY Nome_genero"); g = cur.fetchall()
        cur.execute("SELECT * FROM Editoras ORDER BY Nome_editora"); e = cur.fetchall()
        return render_template('livros_form.html', livro=livro, titulo="Editar Livro", autores=a, generos=g, editoras=e)
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_livros'))
    finally:
        conn.close()

@app.route('/livros/excluir/<int:id>', methods=['POST'])
def excluir_livro(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Livros WHERE ID_livro = %s", (id,))
        conn.commit()
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_livros'))
    finally:
        conn.close()
    return redirect(url_for('listar_livros'))

# --- EMPRESTIMOS ---
@app.route('/emprestimos')
def listar_emprestimos():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    sql = "SELECT E.*, U.Nome_usuario, L.Titulo FROM Emprestimos E LEFT JOIN Usuarios U ON E.Usuario_id=U.ID_usuario LEFT JOIN Livros L ON E.Livro_id=L.ID_livro ORDER BY E.Data_emprestimo DESC"
    cursor.execute(sql)
    emprestimos = cursor.fetchall()
    conn.close()
    return render_template('emprestimos_lista.html', emprestimos=emprestimos)

@app.route('/emprestimos/novo', methods=['GET', 'POST'])
def novo_emprestimo():
    conn = get_db_connection()
    if request.method == 'POST':
        try:
            d = request.form
            cursor = conn.cursor()
            sql = "INSERT INTO Emprestimos (Usuario_id, Livro_id, Data_emprestimo, Data_devolucao_prevista, Data_devolucao_real, Status_emprestimo) VALUES (%s, %s, %s, %s, %s, %s)"
            val = (d['Usuario_id'], d['Livro_id'], d['Data_emprestimo'], d['Data_devolucao_prevista'] or None, d['Data_devolucao_real'] or None, d['Status_emprestimo'] or None)
            cursor.execute(sql, val)
            conn.commit()
            flash("Empréstimo realizado (Estoque atualizado automaticamente pelo trigger).", "success")
            return redirect(url_for('listar_emprestimos'))
        except mysql.connector.Error as err:
            return handle_db_error(err, url_for('novo_emprestimo'))
        finally:
            conn.close()
            
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Usuarios ORDER BY Nome_usuario"); u = cur.fetchall()
    cur.execute("SELECT * FROM Livros ORDER BY Titulo"); l = cur.fetchall()
    conn.close()
    return render_template('emprestimos_form.html', emprestimo=None, titulo="Novo Empréstimo", usuarios=u, livros=l)

@app.route('/emprestimos/editar/<int:id>', methods=['GET', 'POST'])
def editar_emprestimo(id):
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            d = request.form
            cursor = conn.cursor()
            sql = "UPDATE Emprestimos SET Usuario_id=%s, Livro_id=%s, Data_emprestimo=%s, Data_devolucao_prevista=%s, Data_devolucao_real=%s, Status_emprestimo=%s WHERE ID_emprestimo=%s"
            val = (d['Usuario_id'], d['Livro_id'], d['Data_emprestimo'], d['Data_devolucao_prevista'], d['Data_devolucao_real'] or None, d['Status_emprestimo'], id)
            cursor.execute(sql, val)
            conn.commit()
            return redirect(url_for('listar_emprestimos'))

        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM Emprestimos WHERE ID_emprestimo=%s", (id,))
        emp = cur.fetchone()
        cur.execute("SELECT * FROM Usuarios ORDER BY Nome_usuario"); u = cur.fetchall()
        cur.execute("SELECT * FROM Livros ORDER BY Titulo"); l = cur.fetchall()
        return render_template('emprestimos_form.html', emprestimo=emp, titulo="Editar Empréstimo", usuarios=u, livros=l)
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_emprestimos'))
    finally:
        conn.close()

@app.route('/emprestimos/excluir/<int:id>', methods=['POST'])
def excluir_emprestimo(id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Emprestimos WHERE ID_emprestimo = %s", (id,))
        conn.commit()
    except mysql.connector.Error as err:
        return handle_db_error(err, url_for('listar_emprestimos'))
    finally:
        conn.close()
    return redirect(url_for('listar_emprestimos'))

if __name__ == '__main__':
    app.run(debug=True)

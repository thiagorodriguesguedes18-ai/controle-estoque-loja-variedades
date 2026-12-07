from flask import Flask, redirect, render_template_string, request
import sqlite3

app = Flask(__name__)
DB = "estoque.db"


def conectar():
    conexao = sqlite3.connect(DB)
    conexao.row_factory = sqlite3.Row
    return conexao


def inicializar_banco():
    with conectar() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                quantidade INTEGER NOT NULL DEFAULT 0
            )
        """)


HTML = """
<!doctype html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <title>Controle de Estoque</title>
    <style>
  body.alto-contraste {
    background: #000;
    color: #fff;
  }

  body.alto-contraste input,
  body.alto-contraste button {
    background: #000;
    color: #ff0;
    border: 2px solid #ff0;
  }

  body.alto-contraste a {
    color: #0ff;
  }
</style>
</head>
<body>
<button type="button" onclick="document.body.classList.toggle('alto-contraste')">
  Ativar/desativar alto contraste
</button>
    <h1>Controle de Estoque</h1>

    <h2>Cadastrar produto</h2>
    <form method="post" action="/produtos">
        <label for="nome">Nome do produto:</label>
        <input id="nome" name="nome" required>
        <button type="submit">Cadastrar</button>
    </form>

    <h2>Produtos</h2>
    {% if produtos %}
        <ul>
        {% for produto in produtos %}
            <li>
                {{ produto["nome"] }} — Estoque: {{ produto["quantidade"] }}

                <form method="post" action="/movimentar">
                    <input type="hidden" name="id" value="{{ produto['id'] }}">
                    <label>
                        Quantidade:
                        <input type="number" name="quantidade" min="1" required>
                    </label>
                    <button name="tipo" value="entrada">Registrar entrada</button>
                    <button name="tipo" value="saida">Registrar saída</button>
                </form>
            </li>
        {% endfor %}
        </ul>
    {% else %}
        <p>Nenhum produto cadastrado.</p>
    {% endif %}
</body>
</html>
"""


@app.get("/")
def inicio():
    with conectar() as db:
        produtos = db.execute(
            "SELECT id, nome, quantidade FROM produtos ORDER BY nome"
        ).fetchall()

    return render_template_string(HTML, produtos=produtos)


@app.post("/produtos")
def cadastrar_produto():
    nome = request.form.get("nome", "").strip()

    if not nome:
        return "O nome do produto é obrigatório.", 400

    with conectar() as db:
        db.execute(
            "INSERT INTO produtos (nome) VALUES (?)",
            (nome,)
        )

    return redirect("/")


@app.post("/movimentar")
def movimentar_estoque():
    try:
        produto_id = int(request.form["id"])
        quantidade = int(request.form["quantidade"])
        tipo = request.form["tipo"]
    except (KeyError, ValueError):
        return "Dados inválidos.", 400

    if quantidade < 1 or tipo not in {"entrada", "saida"}:
        return "Movimentação inválida.", 400

    with conectar() as db:
        produto = db.execute(
            "SELECT quantidade FROM produtos WHERE id = ?",
            (produto_id,)
        ).fetchone()

        if produto is None:
            return "Produto não encontrado.", 404

        nova_quantidade = produto["quantidade"]

        if tipo == "entrada":
            nova_quantidade += quantidade
        else:
            nova_quantidade -= quantidade

        if nova_quantidade < 0:
            return "Estoque insuficiente.", 400

        db.execute(
            "UPDATE produtos SET quantidade = ? WHERE id = ?",
            (nova_quantidade, produto_id)
        )

    return redirect("/")


if __name__ == "__main__":
    inicializar_banco()
    app.run(debug=True)

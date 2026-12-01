import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, render_template_string, request, redirect, url_for
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
DATABASE_URL = os.getenv("DATABASE_URL")


def get_db_connection():
    url = DATABASE_URL or ""
    url = url.replace("&channel_binding=require", "").replace("channel_binding=require&", "")
    return psycopg2.connect(url)


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Respostas do Formulário • NutriTech</title>
  <style>
    body { font-family: Arial, sans-serif; background: #0b131b; color: #f1f5f9; margin: 0; padding: 32px; }
    .container { max-width: 960px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; margin-bottom: 20px; }
    h1 { margin: 0; font-size: 24px; color: #0af0c6; }
    .btn { background: #0af0c6; color: #06121a; border: none; padding: 10px 16px; border-radius: 8px; font-weight: bold; cursor: pointer; text-decoration: none; }
    .btn-del { background: #ef4444; color: #fff; padding: 6px 10px; border-radius: 6px; font-size: 12px; cursor: pointer; border: none; }
    table { width: 100%; border-collapse: collapse; background: #13202c; border-radius: 10px; overflow: hidden; }
    th, td { padding: 12px 14px; text-align: left; border-bottom: 1px solid #223445; vertical-align: top; }
    th { background: #182938; color: #0af0c6; font-size: 13px; text-transform: uppercase; }
    .vazio { padding: 24px; text-align: center; color: #94a3b8; }
    .erro { background: #451a1a; color: #fecaca; padding: 12px 16px; border-radius: 8px; margin-bottom: 16px; }
  </style>
</head>
<body>
  <div class="container">
    <div class="top">
      <h1>Respostas do Formulário (Neon PostgreSQL)</h1>
      <a class="btn" href="/">Atualizar tabela</a>
    </div>

    {% if erro %}
      <div class="erro">{{ erro }}</div>
    {% endif %}

    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Nome</th>
          <th>E-mail</th>
          <th>Mensagem</th>
          <th>Data/Hora</th>
          <th>Ação</th>
        </tr>
      </thead>
      <tbody>
        {% for item in respostas %}
          <tr>
            <td>{{ item.id }}</td>
            <td>{{ item.nome }}</td>
            <td>{{ item.email }}</td>
            <td>{{ item.mensagem }}</td>
            <td>{{ item.criado_em }}</td>
            <td>
              <form method="POST" action="/excluir/{{ item.id }}" onsubmit="return confirm('Excluir este registro?');">
                <button class="btn-del" type="submit">Excluir</button>
              </form>
            </td>
          </tr>
        {% else %}
          <tr>
            <td colspan="6" class="vazio">Nenhuma resposta encontrada na tabela <strong>respostas_formulario</strong> ainda.</td>
          </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    respostas = []
    erro = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS respostas_formulario (
                id SERIAL PRIMARY KEY,
                nome VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL,
                mensagem TEXT NOT NULL,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cur.execute("SELECT id, nome, email, mensagem, criado_em FROM respostas_formulario ORDER BY id DESC;")
        respostas = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        erro = f"Erro ao consultar o banco: {e}"

    return render_template_string(HTML_TEMPLATE, respostas=respostas, erro=erro)


@app.route("/excluir/<int:resposta_id>", methods=["POST"])
def excluir(resposta_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM respostas_formulario WHERE id = %s;", (resposta_id,))
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print("Erro ao excluir:", e)
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, port=5002)

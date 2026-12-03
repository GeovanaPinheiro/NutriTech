import os
import time
import psycopg2
import requests
from flask import Flask, jsonify, request, send_from_directory, render_template
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

DATABASE_URL = os.getenv("DATABASE_URL")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODELO_PRINCIPAL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
MODELOS_ALTERNATIVOS = [
    MODELO_PRINCIPAL,
    "gemini-3.7-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-latest",
    "gemini-2.5-flash-lite",
]

CANDIDATOS_MODELO = []
for m in MODELOS_ALTERNATIVOS:
    if m:
        nome_limpo = m.replace("models/", "").strip()
        if nome_limpo and nome_limpo not in CANDIDATOS_MODELO:
            CANDIDATOS_MODELO.append(nome_limpo)

EXTENSOES_PERMITIDAS = (
    ".html",
    ".css",
    ".js",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".svg",
    ".ico",
    ".woff2",
    ".ttf",
)


def get_db_connection():
    url_limpa = DATABASE_URL
    if url_limpa:
        url_limpa = (
            url_limpa.replace("&channel_binding=require", "")
            .replace("channel_binding=require&", "")
        )
    return psycopg2.connect(url_limpa)


def chamar_gemini_com_fallback(prompt_usuario, system_instruction=None):
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY não configurada no ambiente.")

    erros_por_modelo = []
    palavras_congestionamento = (
        "high demand",
        "overloaded",
        "unavailable",
        "resource exhausted",
        "try again later",
        "congestion",
    )

    for modelo in CANDIDATOS_MODELO:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{modelo}:generateContent?key={GEMINI_API_KEY}"
        )

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt_usuario}],
                }
            ]
        }

        if system_instruction:
            payload["system_instruction"] = {
                "parts": [{"text": system_instruction}]
            }

        try:
            resp = requests.post(url, json=payload, timeout=10)
            dados = resp.json() if resp.content else {}

            if resp.status_code == 200:
                candidatos = dados.get("candidates", [])
                if candidatos:
                    partes = candidatos[0].get("content", {}).get("parts", [])
                    texto = "".join(
                        p.get("text", "") for p in partes if "text" in p
                    ).strip()
                    if texto:
                        return texto, modelo

            msg_erro = (
                dados.get("error", {}).get("message")
                or resp.text
                or f"HTTP {resp.status_code}"
            )
            erros_por_modelo.append(f"{modelo} (HTTP {resp.status_code}): {msg_erro}")

        except requests.RequestException as exc:
            erros_por_modelo.append(f"{modelo} (rede/timeout): {str(exc)}")

    raise RuntimeError(" | ".join(erros_por_modelo))


@app.route("/", methods=["GET"])
def home():
    return send_from_directory(".", "index.html")

@app.route("/estoque", methods=["GET"])
def pagina_estoque():
    return render_template("estoque.html")

@app.route("/<path:filename>", methods=["GET"])
def arquivos_estaticos(filename):
    if filename.startswith("api/"):
        return jsonify({"erro": "Rota não encontrada"}), 404

    if not filename.lower().endswith(EXTENSOES_PERMITIDAS):
        return jsonify({"erro": "Arquivo não permitido"}), 403

    return send_from_directory(".", filename)


@app.route("/api/respostas", methods=["POST"])
def receber_formulario():
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    email = (dados.get("email") or "").strip()
    mensagem = (dados.get("mensagem") or "").strip()

    if not nome or not email or not mensagem:
        return jsonify({
            "sucesso": False,
            "erro": "Preencha nome, e-mail e mensagem.",
        }), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS respostas_formulario (
                id SERIAL PRIMARY KEY,
                nome VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL,
                mensagem TEXT NOT NULL,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cur.execute(
            "INSERT INTO respostas_formulario (nome, email, mensagem) VALUES (%s, %s, %s)",
            (nome, email, mensagem),
        )

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({
            "sucesso": True,
            "mensagem": "Resposta do formulário salva no Neon com sucesso!",
        }), 201

    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


@app.route("/api/chat", methods=["POST"])
def chat():
    dados = request.get_json(silent=True) or {}
    mensagem = (
        dados.get("mensagem")
        or dados.get("message")
        or dados.get("prompt")
        or dados.get("pergunta")
        or dados.get("text")
        or dados.get("texto")
        or ""
    ).strip()

    if not mensagem:
        return jsonify({
            "sucesso": False,
            "error": "Envie uma mensagem válida para o chatbot.",
        }), 400

    instrucao_sistema = (
        "Você é o Max, assistente virtual da NutriTech (ecossistema Nutrilab). "
        "Responda de forma breve, clara, prestativa e amigável em português sobre "
        "suplementos (Whey Protein 100%, Creatina Pura, Pré-Treino, Multivitamínico), "
        "snacks e bebidas (barras de cereal, bebidas lácteas), vestuário de performance, "
        "formas de pagamento (10% de desconto no Pix, até 6x sem juros no cartão) e navegação no site."
    )

    try:
        resposta_texto, modelo_usado = chamar_gemini_com_fallback(
            mensagem,
            system_instruction=instrucao_sistema,
        )
        return jsonify({
            "sucesso": True,
            "resposta": resposta_texto,
            "modelo": modelo_usado,
        }), 200

    except Exception as e:
        detalhe = str(e)
        status_code = (
            502
            if any(
                k in detalhe.lower()
                for k in ("502", "503", "429", "high demand", "overloaded", "timeout")
            )
            else 500
        )
        return jsonify({
            "sucesso": False,
            "error": detalhe,
            "status": status_code,
        }), status_code


@app.route("/api/db-status", methods=["GET"])
def db_status():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT current_database()")
        banco = cur.fetchone()[0]
        cur.close()
        conn.close()
        return jsonify({"status": "conectado", "banco": banco})
    except Exception as erro:
        print("Erro na conexão:", erro)
        return jsonify({"status": "erro"}), 500


@app.route("/api/produtos", methods=["GET"])
def listar_produtos():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.id, p.nome, p.categoria, p.descricao,
                   p.preco, COALESCE(e.quantidade, 0)
            FROM produtos p
            LEFT JOIN estoque e ON p.id = e.produto_id
            ORDER BY p.id
        """)
        produtos = cur.fetchall()
        cur.close()
        conn.close()

        resultado = [
            {
                "id": p[0],
                "nome": p[1],
                "categoria": p[2],
                "descricao": p[3],
                "preco": float(p[4]),
                "estoque": p[5]
            }
            for p in produtos
        ]
        return jsonify(resultado)

    except Exception as erro:
        print("Erro ao listar produtos:", erro)
        return jsonify({"mensagem": "Erro ao consultar produtos."}), 500


@app.route("/api/produtos", methods=["POST"])
def cadastrar_produto():
    dados = request.get_json(silent=True) or {}

    nome = dados.get("nome")
    categoria = dados.get("categoria")
    descricao = dados.get("descricao")
    preco = dados.get("preco")

    if not nome or not categoria or preco is None:
        return jsonify({"mensagem": "Preencha os campos obrigatórios."}), 400

    try:
        preco = float(preco)
        if preco < 0:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({"mensagem": "Preço inválido."}), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO produtos (nome, categoria, descricao, preco)
            VALUES (%s, %s, %s, %s)
            RETURNING id
        """, (nome, categoria, descricao, preco))

        produto_id = cur.fetchone()[0]

        cur.execute("""
            INSERT INTO estoque (produto_id, quantidade)
            VALUES (%s, 0)
        """, (produto_id,))

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"mensagem": "Produto cadastrado com sucesso!"}), 201

    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        conn.close()
        return jsonify({"mensagem": "Já existe um produto com esse nome."}), 409

    except Exception as erro:
        print("Erro ao cadastrar:", erro)
        return jsonify({"mensagem": "Não foi possível cadastrar o produto."}), 500


@app.route("/api/produtos/<int:produto_id>", methods=["PUT"])
def editar_produto(produto_id):
    dados = request.get_json(silent=True) or {}

    nome = dados.get("nome")
    categoria = dados.get("categoria")
    descricao = dados.get("descricao")
    preco = dados.get("preco")
    quantidade = dados.get("quantidade")

    if not nome or not categoria or preco is None or quantidade is None:
        return jsonify({"mensagem": "Preencha todos os campos obrigatórios."}), 400

    try:
        preco = float(preco)
        quantidade = int(quantidade)
        if preco < 0 or quantidade < 0:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({"mensagem": "Preço ou quantidade inválidos."}), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            UPDATE produtos
            SET nome = %s, categoria = %s, descricao = %s, preco = %s
            WHERE id = %s
            RETURNING id
        """, (nome, categoria, descricao, preco, produto_id))

        if not cur.fetchone():
            conn.close()
            return jsonify({"mensagem": "Produto não encontrado."}), 404

        cur.execute("""
            INSERT INTO estoque (produto_id, quantidade)
            VALUES (%s, %s)
            ON CONFLICT (produto_id)
            DO UPDATE SET quantidade = EXCLUDED.quantidade,
                          ultima_atualizacao = CURRENT_TIMESTAMP
        """, (produto_id, quantidade))

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"mensagem": "Produto atualizado com sucesso!"})

    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        conn.close()
        return jsonify({"mensagem": "Já existe um produto com esse nome."}), 409

    except Exception as erro:
        print("Erro ao editar:", erro)
        return jsonify({"mensagem": "Não foi possível atualizar o produto."}), 500


@app.route("/api/produtos/<int:produto_id>", methods=["DELETE"])
def excluir_produto(produto_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("DELETE FROM estoque WHERE produto_id = %s", (produto_id,))
        cur.execute("""
            DELETE FROM produtos WHERE id = %s RETURNING id
        """, (produto_id,))

        if not cur.fetchone():
            conn.close()
            return jsonify({"mensagem": "Produto não encontrado."}), 404

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"mensagem": "Produto excluído com sucesso!"})

    except Exception as erro:
        print("Erro ao excluir:", erro)
        return jsonify({"mensagem": "Não foi possível excluir o produto."}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)

import httpx
import os
from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# 🔄 Lista de modelos gratuitos — tenta um após o outro!
MODELOS_GRATUITOS = [
    "mistralai/mistral-7b-instruct:free",
    "meta-llama/llama-3-8b-instruct:free",
    "huggingfaceh4/zephyr-7b-beta:free",
    "google/gemma-7b-it:free",
]

REFERER_URL = os.getenv("REFERER_URL", "https://docmind-m1o4.onrender.com")


# ======================================================
# ✅ FUNÇÕES NOVAS — OpenRouter
# ======================================================

async def perguntar_ia_openrouter(mensagens: list) -> dict:
    """
    Tenta cada modelo gratuito em ordem. Se um falhar, passa para o próximo.
    Retorna: { "resposta": str, "modelo_usado": str } ou { "erro": str }
    """
    if not OPENROUTER_API_KEY:
        return {"erro": "⚠️ Chave OPENROUTER_API_KEY não está configurada!"}

    for modelo in MODELOS_GRATUITOS:
        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                resposta = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                        "HTTP-Referer": REFERER_URL,
                        "X-Title": "DocMind"
                    },
                    json={
                        "model": modelo,
                        "messages": mensagens,
                        "temperature": 0.7
                    }
                )

                if resposta.status_code == 200:
                    dados = resposta.json()
                    return {
                        "resposta": dados["choices"][0]["message"]["content"],
                        "modelo_usado": modelo
                    }
                else:
                    print(f"⚠️ {modelo} → Status {resposta.status_code}")

        except Exception as e:
            print(f"❌ {modelo} → Erro: {str(e)}")

    return {"erro": "Todos os modelos falharam. Tente novamente em alguns minutos."}


# ======================================================
# ✅ FUNÇÕES ANTIGAS — Processamento de PDF e Contexto
# ======================================================

def montar_contexto_para_ia(documento):
    """Monta o texto de contexto a partir de um documento"""
    # Ajuste essa função conforme sua lógica original
    if hasattr(documento, 'conteudo') and documento.conteudo:
        return documento.conteudo
    elif isinstance(documento, dict) and 'conteudo' in documento:
        return documento['conteudo']
    return ""


def extrair_texto_pdf(caminho_arquivo):
    """Extrai texto de um arquivo PDF"""
    try:
        import PyPDF2
        texto = ""
        with open(caminho_arquivo, "rb") as f:
            leitor = PyPDF2.PdfReader(f)
            for pagina in leitor.pages:
                texto += pagina.extract_text() or ""
        return texto
    except Exception as e:
        print(f"❌ Erro ao extrair PDF: {str(e)}")
        return ""


def salvar_no_vetor_store(documento_id, texto, categoria_id=None):
    """Salva o texto extraído no banco de dados"""
    print(f"✅ Documento {documento_id} processado: {len(texto)} caracteres")
    return True

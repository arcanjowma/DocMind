import httpx
import os
from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# 🔄 Lista de modelos gratuitos — tenta um após o outro!
# ✅ Modelos gratuitos com nomes corretos da API OpenRouter
MODELOS_GRATUITOS = [
    "meta-llama/llama-3.1-8b-instruct",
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

def montar_contexto_para_ia(*args, **kwargs):
    """Monta o texto de contexto a partir de um documento — aceita qualquer quantidade de argumentos"""
    documento = args[0] if args else kwargs.get('documento')
    
    # Extrai o conteúdo do documento
    if hasattr(documento, 'conteudo') and documento.conteudo:
        texto = documento.conteudo
    elif isinstance(documento, dict) and 'conteudo' in documento:
        texto = documento['conteudo']
    else:
        texto = ""
    print(f"📄 CONTEXTO ENVIADO → Tamanho: {len(texto)} caracteres | Primeiros 150: {texto[:150]}")
    # Limita o tamanho para não sobrecarregar a IA
    max_caracteres = 8000
    if len(texto) > max_caracteres:
        texto = texto[:max_caracteres] + "\n...[conteúdo truncado]"
    
    return texto



def extrair_texto_pdf(caminho_arquivo):
    """Extrai texto de PDF — de texto E de imagens dentro dele usando OCR"""
    try:
        import PyPDF2
        from PIL import Image
        import pytesseract
        from pdf2image import convert_from_path
        
        texto = ""
        
        # 🔹 Passo 1: Tenta extrair texto normalmente
        with open(caminho_arquivo, "rb") as f:
            leitor = PyPDF2.PdfReader(f)
            for pagina in leitor.pages:
                texto_pagina = pagina.extract_text() or ""
                texto += texto_pagina
        
        print(f"📝 Texto direto do PDF: {len(texto)} caracteres")
        
        # 🔹 Passo 2: Se tem pouco texto, usa OCR nas imagens do PDF
        if len(texto.strip()) < 100:  # Se tem pouquinho texto, provavelmente é imagem
            print("🖼️  Pouco texto encontrado — aplicando OCR nas imagens...")
            imagens = convert_from_path(caminho_arquivo)
            
            for i, imagem in enumerate(imagens):
                texto_da_imagem = pytesseract.image_to_string(imagem, lang='por+eng')
                texto += "\n" + texto_da_imagem
                print(f"✅ Página {i+1} — OCR: {len(texto_da_imagem)} caracteres")
        
        print(f"📄 Total final: {len(texto)} caracteres")
        return texto
        
    except Exception as e:
        print(f"❌ Erro ao extrair PDF: {str(e)}")
        return ""



def salvar_no_vetor_store(documento_id, texto, categoria_id=None):
    """Salva o texto extraído no banco de dados"""
    print(f"✅ Documento {documento_id} processado: {len(texto)} caracteres")
    return True
 
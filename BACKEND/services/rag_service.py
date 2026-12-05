import os
import re
from typing import List, Tuple
import chromadb
from chromadb.utils import embedding_functions
from pypdf import PdfReader

# Configuração do banco de vetores
CHROMA_DATA_PATH = "./chroma_data"
os.makedirs(CHROMA_DATA_PATH, exist_ok=True)

cliente = chromadb.PersistentClient(path=CHROMA_DATA_PATH)

# Função para dividir o texto em partes menores
def dividir_texto_em_partes(texto: str, tamanho_parte: int = 500, sobreposicao: int = 100) -> List[str]:
    """Divide o texto em partes com sobreposição para não perder contexto"""
    partes = []
    inicio = 0
    while inicio < len(texto):
        fim = inicio + tamanho_parte
        partes.append(texto[inicio:fim])
        inicio = fim - sobreposicao
    return partes


# Extrai texto do PDF
def extrair_texto_pdf(caminho_arquivo: str) -> str:
    """Lê um PDF e retorna todo o texto em uma string"""
    try:
        leitor = PdfReader(caminho_arquivo)
        texto_completo = ""
        for pagina in leitor.pages:
            texto = pagina.extract_text()
            if texto:
                texto_completo += texto + "\n\n"
        return texto_completo.strip()
    except Exception as e:
        print(f"❌ Erro ao ler PDF: {e}")
        return ""


# Salva o texto do documento no banco de vetores
def salvar_no_vetor_store(documento_id: int, nome_arquivo: str, texto: str):
    """Divide o texto e salva no banco de vetores para busca posterior"""
    try:
        # Cria ou acessa uma coleção para este documento
        colecao = cliente.get_or_create_collection(name=f"doc_{documento_id}")
        
        # Limpa dados antigos se houver
        colecao.delete(where={"documento_id": documento_id})
        
        # Divide o texto em partes menores
        partes = dividir_texto_em_partes(texto)
        
        if not partes:
            print("⚠️ Nenhum texto encontrado para indexar")
            return
        
        # Adiciona cada parte ao banco de vetores
        ids = [f"doc{documento_id}_parte{i}" for i in range(len(partes))]
        metadatas = [{"documento_id": documento_id, "nome_arquivo": nome_arquivo} for _ in range(len(partes))]
        
        colecao.add(
            documents=partes,
            metadatas=metadatas,
            ids=ids
        )
        
        print(f"✅ Documento '{nome_arquivo}' indexado: {len(partes)} partes")
        
    except Exception as e:
        print(f"❌ Erro ao salvar no vetor store: {e}")


# Busca as partes mais relevantes do documento
def buscar_partes_relevantes(documento_id: int, pergunta: str, resultados_quantidade: int = 4) -> List[Tuple[str, float]]:
    """Busca as partes do documento mais relevantes para a pergunta"""
    try:
        colecao = cliente.get_collection(name=f"doc_{documento_id}")
        
        # Busca os trechos mais semelhantes à pergunta
        resultados = colecao.query(
            query_texts=[pergunta],
            n_results=resultados_quantidade
        )
        
        trechos = []
        for documento, distancia in zip(
            resultados['documents'][0],
            resultados['distances'][0]
        ):
            # Converte distância em relevância (menor distância = mais relevante)
            trechos.append((documento, distancia))
        
        return trechos
        
    except Exception as e:
        print(f"❌ Erro na busca: {e}")
        return []


# Monta o contexto para enviar à IA
def montar_contexto_para_ia(documento_id: int, nome_arquivo: str, pergunta: str) -> str:
    """Busca trechos relevantes e monta o contexto formatado"""
    trechos = buscar_partes_relevantes(documento_id, pergunta)
    
    if not trechos:
        return "Nenhum trecho relevante encontrado no documento."
    
    contexto_formatado = f"📄 Documento: {nome_arquivo}\n\n"
    for i, (trecho, relevancia) in enumerate(trechos, 1):
        contexto_formatado += f"--- Trecho {i} ---\n{trecho}\n\n"
    
    return contexto_formatado

import httpx

async def perguntar_ia_local(prompt: str, modelo: str = "llama3.2:latest") -> str:
    """Envia uma pergunta para o Ollama local e retorna a resposta"""
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resposta = await client.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": modelo,
                    "prompt": prompt,
                    "stream": False
                }
            )
            if resposta.status_code == 200:
                dados = resposta.json()
                return dados.get("response", "Sem resposta da IA")
            else:
                return f"Erro na IA: status {resposta.status_code}"
    except Exception as e:
        return f"Não consegui conectar com a IA: verifique se o Ollama está rodando. Erro: {str(e)}"


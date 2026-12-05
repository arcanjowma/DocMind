 
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import settings
from app.services.embedding_service import get_embedding
from app.infrastructure.vector_store import get_vector_store
from app.infrastructure.llm_gateway import get_llm_provider

SYSTEM_PROMPT = """
Você é um assistente da DocMind. Responda APENAS com base no contexto fornecido abaixo.
Se a resposta não estiver no contexto, diga: "Não encontrei essa informação nos documentos disponíveis."
Não invente informações. Cite sempre a fonte e a página quando disponível.
Mantenha as respostas claras e diretas.
"""

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=settings.CHUNK_SIZE,
    chunk_overlap=settings.CHUNK_OVERLAP,
    separator=["\n\n", "\n", ". ", " ", ""],
    is_separator_regex=False
)

async def gerar_chunks_e_embeddings(
    texto: str,
    doc_id: str,
    nome_arquivo: str,
    categoria_id: int = None
):
    chunks = text_splitter.split_text(texto)
    
    metadatas = []
    for i, chunk in enumerate(chunks):
        pagina_info = ""
        if "--- Página" in chunk:
            partes = chunk.split("--- Página")
            if len(partes) > 1:
                pagina_info = partes[1].split("---")[0].strip()
        
        metadatas.append({
            "documento_id": doc_id,
            "nome_arquivo": nome_arquivo,
            "pagina": pagina_info or f"~{i+1}",
            "categoria_id": categoria_id,
            "chunk_indice": i
        })
    
    return chunks, metadatas

class RAGService:
    def __init__(self):
        self.vector_store = get_vector_store()
        self.llm = get_llm_provider()
    
    async def query(self, pergunta: str, filtros: Dict = None) -> Dict[str, Any]:
        pergunta_embedding = await get_embedding(pergunta)
        
        resultados = self.vector_store.search(
            query_embedding=pergunta_embedding,
            limit=settings.TOP_K_RESULTS,
            filters=filtros
        )
        
        resultados = [r for r in resultados 
                      if r["similarity"] >= settings.SIMILARITY_THRESHOLD]
        
        if not resultados:
            return {
                "resposta": "Não encontrei essa informação nos documentos disponíveis.",
                "fontes": []
            }
        
        contexto = self._formatar_contexto(resultados)
        mensagens = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Contexto:\n{contexto}\n\nPergunta: {pergunta}"}
        ]
        
        resposta_texto = await self.llm.generate(mensagens)
        
        return {
            "resposta": resposta_texto,
            "fontes": [
                {
                    "documento": r["metadata"].get("nome_arquivo", "Desconhecido"),
                    "pagina": r["metadata"].get("pagina", "—"),
                    "trecho": r["documento"][:200] + "..."
                }
                for r in resultados
            ]
        }
    
    def _formatar_contexto(self, resultados: List[Dict]) -> str:
        blocos = []
        for idx, r in enumerate(resultados, 1):
            meta = r["metadata"]
            blocos.append(
                f"--- Trecho {idx} | Arquivo: {meta.get('nome_arquivo')}, "
                f"Página: {meta.get('pagina')} ---\n{r['documento']}"
            )
        return "\n\n".join(blocos)

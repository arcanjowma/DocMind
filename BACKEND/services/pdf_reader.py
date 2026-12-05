 
from pypdf import PdfReader
from pathlib import Path
import os

UPLOAD_DIR = Path("uploads")

def extrair_texto_pdf(caminho_arquivo: str) -> str:
    """Lê um PDF e retorna todo o texto como uma string"""
    try:
        leitor = PdfReader(caminho_arquivo)
        texto_completo = ""
        
        for numero_pagina, pagina in enumerate(leitor.pages):
            texto_pagina = pagina.extract_text()
            if texto_pagina:
                texto_completo += f"\n--- Página {numero_pagina + 1} ---\n{texto_pagina}"
        
        if not texto_completo.strip():
            return "⚠️ Não foi possível extrair texto deste PDF (pode ser apenas imagens)."
        
        return texto_completo
    except Exception as erro:
        return f"❌ Erro ao ler PDF: {str(erro)}"

def truncar_texto(texto: str, max_caracteres: int = 3000) -> str:
    """Limita o tamanho do texto para não sobrecarregar"""
    if len(texto) <= max_caracteres:
        return texto
    return texto[:max_caracteres] + "\n\n... [texto cortado por limite de tamanho]"

 
import pdfplumber
from typing import Tuple

def extrair_texto_e_paginas(caminho_pdf: str) -> Tuple[str, int]:
    texto_completo = ""
    total_paginas = 0
    
    with pdfplumber.open(caminho_pdf) as pdf:
        total_paginas = len(pdf.pages)
        for pagina in pdf.pages:
            texto_pagina = pagina.extract_text() or ""
            texto_completo += f"\n--- Página {pagina.page_number} ---\n{texto_pagina}"
    
    return texto_completo, total_paginas

 
import pytesseract
from PIL import Image
import pdfplumber
from typing import Tuple
import io

def aplicar_ocr_se_necessario(texto: str, caminho_pdf: str) -> Tuple[str, bool]:
    texto_limpo = texto.strip()
    
    if len(texto_limpo) > 100:
        return texto, False
    
    texto_ocr = ""
    
    with pdfplumber.open(caminho_pdf) as pdf:
        for idx, pagina in enumerate(pdf.pages, 1):
            imagem = pagina.to_image()
            img_pil = imagem.original
            texto_pagina = pytesseract.image_to_string(img_pil, lang='por+eng')
            texto_ocr += f"\n--- Página {idx} ---\n{texto_pagina}"
    
    if len(texto_ocr.strip()) > len(texto_limpo):
        return texto_ocr, True
    
    return texto if texto_limpo else texto_ocr, len(texto_ocr.strip()) > 0

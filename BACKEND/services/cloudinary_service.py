import os
import cloudinary
import cloudinary.uploader
from dotenv import load_dotenv

load_dotenv()

# Configuração automática pelas variáveis de ambiente
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET")
)

def enviar_para_cloudinary(caminho_arquivo, pasta_usuario=None):
    """Envia um arquivo para o Cloudinary e retorna a URL pública"""
    try:
        pasta = f"docmind/{pasta_usuario}" if pasta_usuario else "docmind"
        
        resultado = cloudinary.uploader.upload(
            caminho_arquivo,
            folder=pasta,
            resource_type="auto",  # Detecta automaticamente que é PDF
            use_filename=True,
            unique_filename=False
        )
        
        return {
            "sucesso": True,
            "url": resultado["secure_url"],
            "public_id": resultado["public_id"]
        }
    except Exception as e:
        print(f"❌ Erro no upload para Cloudinary: {str(e)}")
        return {"sucesso": False, "erro": str(e)}

def excluir_do_cloudinary(public_id):
    """Exclui um arquivo do Cloudinary pelo public_id"""
    try:
        resultado = cloudinary.uploader.destroy(public_id, resource_type="auto")
        return resultado.get("result") == "ok"
    except Exception as e:
        print(f"❌ Erro ao excluir do Cloudinary: {str(e)}")
        return False
 

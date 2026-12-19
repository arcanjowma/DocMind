from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routers import usuarios, documentos, categorias, chat, conversas
from routers import usuarios, documentos, categorias, chat
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from routers import conversas
from routers import recuperar_senha
from routers.admin import router as admin_router
from routers import admin_usuarios
from routers import admin_documentos
from routers import admin_config
from routers import admin_auditoria


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🔄 Inicializando banco de dados...")
    await init_db()
    print("✅ Banco de dados pronto!")
    yield
    print("👋 Servidor encerrado")

app = FastAPI(
    title="DocMind — Biblioteca Inteligente",
    description="Sistema de consulta a documentos com IA",
    version="1.0.0",
    lifespan=lifespan,
    redirect_slashes=True
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ✅ Registra todas as rotas 
app.include_router(usuarios.router)
app.include_router(documentos.router)
app.include_router(categorias.router)
app.include_router(chat.router)
app.include_router(conversas.router)
app.include_router(recuperar_senha.router)
app.include_router(admin_router)
app.include_router(admin_usuarios.router)
app.include_router(admin_documentos.router)
app.include_router(admin_config.router)
app.include_router(admin_auditoria.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}

# 📂 Configurar pasta de arquivos estáticos
STATIC_FOLDER = Path(__file__).parent / "static"

if STATIC_FOLDER.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_FOLDER)), name="static")
    print(f"✅ Pasta static encontrada em: {STATIC_FOLDER}")
else:
    print(f"⚠️ Pasta static NÃO encontrada em: {STATIC_FOLDER}")

ASSETS_FOLDER = Path(__file__).parent / "assets"
if ASSETS_FOLDER.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS_FOLDER)), name="assets")
    print(f"✅ Pasta assets encontrada em: {ASSETS_FOLDER}")
else:
    print(f"⚠️ Pasta assets NÃO encontrada em: {ASSETS_FOLDER}")

# 📂 Servir arquivos do site
# 📂 Servir TODOS os arquivos da pasta static
STATIC_FOLDER = Path(__file__).parent / "static"

if STATIC_FOLDER.exists():
    # Servir a pasta inteira de arquivos estáticos
    app.mount("/", StaticFiles(directory=str(STATIC_FOLDER), html=True), name="static")
    print(f"✅ Pasta static carregada: {STATIC_FOLDER}")
else:
    print(f"⚠️ Pasta static NÃO encontrada em: {STATIC_FOLDER}")



# ✅ Página inicial — servir index.html
@app.get("/")
async def pagina_inicial():
    index_path = STATIC_FOLDER / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {
        "mensagem": "DocMind está funcionando! 🚀",
        "observacao": "Coloque index.html na pasta /static/ para ver a página inicial"
    }

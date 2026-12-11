from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routers import usuarios, documentos, categorias, chat
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path



  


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
    redirect_slashes=True  # ✅ Adicione esta linha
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
app.include_router(chat.router)  
app.include_router(chat.router) 
app.include_router(categorias.router) 


@app.get("/")
async def root():
    return {
        "mensagem": "DocMind está funcionando! 🚀",
        "documentacao": "http://localhost:8000/docs",
        "versao": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {"status": "ok"}
 
# Servir arquivos estáticos (frontend)
static_path = Path(__file__).parent / "static"
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

# Rota principal — servir index.html
@app.get("/")
async def read_root():
    index_path = static_path / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"mensagem": "DocMind está funcionando! 🚀"}


# Servir arquivos do site
STATIC_FOLDER = Path(__file__).parent / "static"

if STATIC_FOLDER.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_FOLDER)), name="static")

# Página inicial
@app.get("/")
async def pagina_inicial():
    index_path = STATIC_FOLDER / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"mensagem": "Pasta static/index.html não encontrada"}

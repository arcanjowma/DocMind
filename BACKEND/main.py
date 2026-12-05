from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routers import usuarios, documentos, categorias, chat

  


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

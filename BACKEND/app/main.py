from database import init_db
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Executa na inicialização
    await init_db()
    yield
    # Executa no encerramento (se precisar)
    pass

app = FastAPI(title="DocMind - Biblioteca Inteligente", lifespan=lifespan)


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rotas
app.include_router(auth.router, prefix=settings.API_V1_STR + "/auth", tags=["Autenticação"])
app.include_router(users.router, prefix=settings.API_V1_STR + "/users", tags=["Usuários"])
app.include_router(documents.router, prefix=settings.API_V1_STR + "/documents", tags=["Documentos"])
app.include_router(conversations.router, prefix=settings.API_V1_STR + "/conversations", tags=["Conversas"])
app.include_router(search.router, prefix=settings.API_V1_STR + "/search", tags=["Busca"])
app.include_router(categories.router, prefix=settings.API_V1_STR + "/categories", tags=["Categorias"])
app.include_router(admin.router, prefix=settings.API_V1_STR + "/admin", tags=["Administração"])

@app.get("/")
def root():
    return {
        "projeto": settings.PROJECT_NAME,
        "versao": settings.VERSION,
        "status": "online",
        "documentacao": "/docs"
    }

@app.get("/health")
def health_check():
    return {"status": "ok"}

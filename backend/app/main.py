from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import empresas, lms, decisores, prospeccao, auto_prospeccao

app = FastAPI(
    title="Woli Nexus API",
    description="Plataforma de Inteligência Comercial e Rastreabilidade B2B",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(empresas.router)
app.include_router(lms.router)
app.include_router(decisores.router)
app.include_router(prospeccao.router)
app.include_router(auto_prospeccao.router)


@app.get("/health", tags=["Health"])
async def health_check():
    from app.core.database import get_connection
    try:
        conn = get_connection()
        conn.close()
        db_status = "ok"
    except Exception as e:
        db_status = f"erro: {str(e)}"

    return {"status": "ok", "database": db_status}

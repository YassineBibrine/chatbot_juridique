
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.router import router

app = FastAPI(
    title=settings.PROJECT_NAME,
    debug=settings.DEBUG
)

# Autoriser la communication avec React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ajouter les routes du chatbot
app.include_router(
    router,
    prefix=settings.API_V1_PREFIX
)


@app.get("/")
async def home():
    return {
        "message": "Bienvenue sur Qanouni API",
        "status": "active"
    }

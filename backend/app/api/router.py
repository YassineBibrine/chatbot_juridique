from fastapi import APIRouter
from app.api.chat import ChatRequest, ChatResponse

router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    return ChatResponse(
        response=f"لقد توصلت بسؤالك: {request.message}"
    )
    


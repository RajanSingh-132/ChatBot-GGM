from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from services.ai_services import generate_ai_response
from services.conversationsSaver import save_chat, get_chat_history
from utils.jwt_handler import decode_access_token


router = APIRouter()
security = HTTPBearer()



@router.post("/chat")
async def chat(
    data: dict,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    user_message = data.get("message")

    history = get_chat_history(user_id)

    ai_text = generate_ai_response(user_id, user_message, history)

    save_chat(user_id, user_message, ai_text)

    return {"response": ai_text}

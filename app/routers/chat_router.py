from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_async_session
import json

from app.models.pydantic.chat_pydantic import AdminPayload
from app.services.IT_chat_service import ChatService
from app.services.application_service import ApplicationService
from app.services.memory_manager import MemoryManager


router = APIRouter(prefix="/chat", tags = ['AI_chat'])
 
@router.post('/')
async def ai_chat(question: AdminPayload, db: AsyncSession = Depends(get_async_session)):
    llm_service = ChatService(db)
    application_service = ApplicationService(db= db)
    memory_manager = MemoryManager(db)

    application = application_service.get(question.session_id)
    if application:
        if not application_service.is_completed:
            if application and (application.get("state").startswith("APPLICATION_") or application.get("state") == 'AWAITING_CONFIRMATION'):
                print("[FSM] application in progress — routing to application_service")
                response = await application_service.handle_applicatoon(chat_data=question)
                memory_manager.save_message(session_id= question.session_id, user_input= question.query, assistant_response= response)
                return {'response' : response}

    llm_output = await llm_service.chat(chat_data=question)

    print(f"*******RAW LLM OUTPUT*******\n\n{llm_output}\n")

    try:
        parsed = json.loads(llm_output)
        activate_scheduler = parsed.get("activate_scheduler", "FALSE")
        assistant_text = parsed.get("conversational_response", "I'm here to assist you.")
    except:
        activate_scheduler = "FALSE"
        assistant_text = llm_output

    print("activate_scheduler------------------------------>>>>>>", activate_scheduler)
    print("assistant text--------------------------------->>>>>>>", assistant_text)

    if activate_scheduler.upper() == "TRUE":
        response =await application_service.handle_applicatoon(chat_data=question)

        print(f"*****RESPONSE*****\n\n{response}")
        await memory_manager.save_message(
                session_id= question.session_id,
                user_input= question.query,
                assistant_response= response
            )
        return {"response" : response}
    
    await memory_manager.save_message(
                session_id= question.session_id,
                user_input= question.query,
                assistant_response= assistant_text
            )
    print(f"*****ASSISTANT_TEXT*****\n\n{assistant_text}")
    return {'response' : assistant_text}
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.models.schemas import CopilotRequest, CopilotResponse
from app.services.stream_state import stream_state


router = APIRouter(prefix='/api', tags=['climate'])


@router.get('/cities')
async def get_cities() -> list[str]:
    return await stream_state.list_cities()


@router.get('/live-data')
async def get_live_data():
    return await stream_state.get_live_data()


@router.get('/alerts')
async def get_alerts():
    return await stream_state.get_alerts()


@router.get('/trends')
async def get_trends():
    return await stream_state.get_trends()


@router.post('/copilot', response_model=CopilotResponse)
async def ask_copilot(payload: CopilotRequest) -> CopilotResponse:
    answer, sources = await stream_state.copilot_answer(payload.question, payload.city)
    return CopilotResponse(answer=answer, sources=sources)


@router.post('/copilot/stream')
async def ask_copilot_stream(payload: CopilotRequest):
    answer, _ = await stream_state.copilot_answer(payload.question, payload.city)

    async def generate():
        for token in answer.split(' '):
            yield f"{token} "

    return StreamingResponse(generate(), media_type='text/plain')

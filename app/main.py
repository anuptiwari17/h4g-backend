import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.services.stream_state import stream_state


settings = get_settings()
polling_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global polling_task
    try:
        await stream_state.ingest_once()
    except Exception:
        pass
    polling_task = asyncio.create_task(stream_state.run_polling_loop())
    yield
    if polling_task:
        polling_task.cancel()


app = FastAPI(
    title='GreenPulse AI - Real-Time Climate Risk Copilot',
    version='1.0.0',
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(router)


@app.get('/health')
async def health() -> dict[str, str]:
    return {'status': 'ok', 'service': 'greenpulse-ai-backend'}

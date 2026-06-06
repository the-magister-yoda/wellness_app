from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.schemas import UserInputRequest, ScheduleResponse
from app.service import LLMService, LLMPipelineException
from app.logger import setup_logger, logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Инициализация логгера при старте приложения
    setup_logger()
    logger.info("Application lifespan started")
    yield
    logger.info("Application lifespan stopped")

app = FastAPI(
    title="Wellness AI Stable LLM Pipeline",
    version="1.0.0",
    lifespan=lifespan
)


llm_service = LLMService()


@app.exception_handler(LLMPipelineException)
async def llm_pipeline_exception_handler(request, exc: LLMPipelineException):
    # Глобальный перехватчик ошибок пайплайна ИИ
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={
            "status": "error",
            "message": exc.message,
            "details": exc.details
        }
    )


@app.post(
    "/api/schedule", 
    response_model=ScheduleResponse,
    status_code=status.HTTP_200_OK,
    summary="Сгенерировать персональное wellness-расписание"
)
async def create_wellness_schedule(payload: UserInputRequest):
    return await llm_service.generate_schedule(payload)
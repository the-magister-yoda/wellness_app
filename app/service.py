import json

from openai import AsyncOpenAI, APIConnectionError, APITimeoutError, APIStatusError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.config import settings
from app.schemas import UserInputRequest, ScheduleResponse
from app.logger import logger


class LLMPipelineException(Exception):
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.details = details or {}


class LLMService:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=5),
        retry=retry_if_exception_type((APIConnectionError, APITimeoutError)),
        reraise=True
    )


    async def call_openai_api(self, messages: list) -> str:
        try:
            response = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=messages,
                temperature=0.3, 
                timeout=settings.LLM_TIMEOUT,
                response_format={"type": "json_object"} # Обязательно нужен чтобы получить JSON формат 
            )
            return response.choices[0].message.content
        except APIStatusError as e:
            if e.status_code == 429:
                logger.warning("OPENAI error limit, retrying")
            raise e


    async def generate_schedule(self, user_data: UserInputRequest) -> ScheduleResponse:    
        # Базовый системный промпт со строгим требованием схемы
        system_instruction = (
            "Ты AI эксперт по wellness и ментальному здоровью. Ты должен составить расписание различных практик."
            "Ты должен вернуть ответ СТРОГО в формате JSON, соответствующем следующей JSON-схеме:\n"
            f"{json.dumps(ScheduleResponse.model_json_schema(), ensure_ascii=False)}\n"
            "Возвращай только чистый объект JSON."
        )

        user_prompt = f"Составь расписание. Настроение: {user_data.mood}, Энергия: {user_data.energy}, Доступное время: {user_data.time_available} минут."

        messages = [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt}
        ]

        for attempt in range(1, settings.MAX_LLM_RETRIES + 1):
            log = logger.bind(attempt=attempt, user_input=user_data.model_dump())
            log.info("Sending request to LLM")

            try:
                raw_response = await self._call_openai_api(messages)
                
                validated_data = ScheduleResponse.model_validate_json(raw_response)
                
                log.info("LLM Pipeline Success", response=validated_data.model_dump())
                return validated_data

            except (json.JSONDecodeError, Exception) as e:
                error_msg = str(e)
                log.error("LLM Validation or Network failure", error=error_msg)

                if attempt == settings.MAX_LLM_RETRIES:
                    log.critical("All LLM pipeline retries exhausted")
                    raise LLMPipelineException(
                        message="Не получилось сделать правильное расписание после нескольких попыток.",
                        details={"last_error": error_msg}
                    )

                # Добавляем в историю диалога сломанный ответ модели и сообщение об ошибке чтобы починить 
                if 'raw_response' in locals():
                    messages.append({"role": "assistant", "content": raw_response})
                    messages.append({
                        "role": "user", 
                        "content": f"Твой предыдущий ответ вызвал ошибку: {error_msg}. Исправь его и верни валидный JSON строго по схеме."
                    })
                else:
                    messages.append({"role": "user", "content": f"Повтори запрос. Произошла системная ошибка: {error_msg}"})
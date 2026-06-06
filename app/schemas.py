from typing import List
from pydantic import BaseModel, Field, field_validator


class UserInputRequest(BaseModel):
    mood: str = Field(..., description="Текущее настроение пользователя")
    energy: str = Field(..., description="Уровень энергии пользователя")
    time_available: int = Field(..., ge=10, le=180, description="Доступное время в минутах от 10 до 180")

# Схема ответа, которвя нам нужна  от ИИ
class PracticeItem(BaseModel):
    time: str = Field(..., description="Время начала в формате ЧЧ:ММ")
    practice: str = Field(..., description="Название практики")
    duration: int = Field(..., description="Длительность в минутах")
    type: str = Field(..., description="Тип (медитация, упражнение, дыхание и т.д.)")


class ScheduleResponse(BaseModel):
    schedule: List[PracticeItem]
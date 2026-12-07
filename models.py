import operator
import re
from datetime import datetime
from typing import Self, Literal, TypedDict, Annotated, Any

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, Field, model_validator, field_validator


class SearchRequest(BaseModel):
    """Модель для пошуку за списком запитів."""

    queries: list[str] = Field(description="Список запитів для пошуку")

    @model_validator(mode="after")
    def validate_queries(self) -> Self:
        if not self.queries:
            raise ValueError("queries не можу бути порожнім")

        if len(self.queries) > 10:
            raise ValueError("заборонено більше 10 запитів за виклик")

        return self


LogLevel = Literal["TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"]
LOG_PATTERN = re.compile(
    r"^(?P<timestamp>\S+)\s+"
    r"(?P<level>TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\s+"
    r"\[(?P<service_name>[^\]]+)\]\s+"
    r"\[(?P<component_name>[^\]]+)\]\s+"
    r"(?P<message>.*)$"
)


class ServiceLog(BaseModel):
    """Системний лог."""

    timestamp: datetime | None = Field(
        default=None, description="Дата та час запису логу"
    )
    service_name: str | None = Field(default=None, description="Назва сервісу")
    component_name: str | None = Field(
        default=None, description="Назва компонента сервісу"
    )
    level: LogLevel | None = Field(default=None, description="Рівень логування")
    message: str | None = Field(default=None, description="Текст повідомлення логу")


class ServiceLogRequest(BaseModel):
    """Запит з фільтрами на отримання логів з файлу."""

    path: str = Field(description="Шлях до файлу")
    timestampGte: datetime = Field(
        default=None, description="Дата та час початку запису логів"
    )
    timestampLte: datetime = Field(
        default=None, description="Дата та час закінчення запису логів"
    )
    search: str = Field(default=None, description="Текст пошуку по записам")
    serviceNameIn: list[str] | None = Field(
        default=None, description="Список імен сервісів"
    )
    levelIn: list[LogLevel] | None = Field(
        default=None, description="Список рівнів логування"
    )

    @model_validator(mode="after")
    def validate_timestamps(self) -> Self:
        if self.timestampGte and self.timestampLte:
            if self.timestampGte > self.timestampLte:
                raise ValueError("timestampGte має бути раніше за timestampLte")
        return self


class GenerateReportRequest(BaseModel):
    """Модель для генерації звіту по інциденту."""

    path: str = Field(description="Шлях до файлу для збереження звіту")
    content: str = Field(description="Текст звіту, що має бути збережено до файлу")

    @model_validator(mode="after")
    def validate_content(self) -> Self:
        if not self.content or len(self.content.strip()) == 0:
            raise ValueError("content не може бути пустим")

        return self


class FileTreeRequest(BaseModel):
    """Модель для отримання ієрархічної структури файлів та директорій."""

    path: str = Field(default=None, description="Шлях до директорії")
    prefix: str = Field(default="", description="Префікс для відображення дерева")


ExecutionMode = Literal["react", "plan"]


class RoutingDecision(BaseModel):
    mode: ExecutionMode = Field(description="Стратегія виконання завдання")
    reason: str = Field(description="Коротке обґрунтування вибору стратегії")


ToolName = Literal[
    "parallel_search",
    "get_file_tree",
    "get_service_logs",
    "generate_incident_report",
    "search_knowledge",
    "service_status",
    "metrics_query",
    "dns_lookup",
    "service_restart",
]


class PlanStep(BaseModel):
    step: int = Field(description="Порядковий номер кроку")
    action: str = Field(description="Дія, яку має виконати агент")
    tool: ToolName | None = Field(
        default=None, description="Інструмент для виконання дії"
    )
    tool_args: dict = Field(default_factory=dict)
    expected_result: str = Field(description="Очікуваний результат виконання кроку")


class AgentPlan(BaseModel):
    goal: str = Field(description="Мета виконання завдання")
    steps: list[PlanStep] = Field(
        description="Послідовний план дій агента", min_length=1
    )


class StepResult(BaseModel):
    step: PlanStep = Field(description="Крок плану виконання")
    result: str = Field(description="Результат виконання кроку")
    success: bool = True


class AgentAnswer(BaseModel):
    answer: str = Field(description="Відповідь користувачу")
    confidence: float = Field(
        description="Рівень впевненості агента у відповіді від 0 до 1", ge=0.0, le=1.0
    )
    sources: list[str] = Field(
        default_factory=list,
        description="Джерела інформації, використані для формування відповіді",
    )


class ReplanDecision(BaseModel):
    """Модель для оновлення плану."""

    decision: Literal["continue", "replan", "finish"] = Field(
        ...,
        description=(
            "continue — продовжити поточний план; "
            "replan — замінити поточний план; "
            "finish — завершити виконання"
        ),
    )

    reason: str = Field(
        ...,
        description="Обґрунтування рішення",
        min_length=1,
    )

    plan: AgentPlan | None = Field(
        default=None,
        description="Оновлений план. Лише для replan",
    )

    answer: AgentAnswer | None = Field(
        default=None, description="Фінальна відповідь, якщо завдання виконано"
    )

    @model_validator(mode="after")
    def validate_result(self) -> Self:
        match self.decision:
            case "continue":
                if self.plan is not None or self.answer is not None:
                    raise ValueError("Continue requires no plan or answer")

            case "replan":
                if self.plan is None or self.answer is not None:
                    raise ValueError("Replan requires an updated plan")

            case "finish":
                if self.answer is None or self.plan is not None:
                    raise ValueError("Finish requires a final answer")

        return self


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

    routing: RoutingDecision | None

    initial_plan: AgentPlan | None
    plan: AgentPlan | None

    completed_steps: Annotated[list[StepResult], operator.add]

    answer: dict | None

    step_count: int
    max_steps: int
    replan_count: int

    status: str
    stop_reason: str | None


class DocumentationSearchRequest(BaseModel):
    """Запит для пошуку даних у документації."""

    query: str = Field(
        min_length=1,
        description="Текст семантичного пошуку",
    )

    k: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Кількість релевантних фрагментів",
    )

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Query cannot be empty")

        return value.strip()


class ServiceStatusRequest(BaseModel):
    service_name: str = Field(..., min_length=1, description="Назва сервісу")


class MetricsQueryRequest(BaseModel):
    service: str = Field(..., min_length=1, description="Назва сервісу")

    metric: Literal["cpu", "ram", "requests_per_second", "runners", "errors"] = Field(
        ..., description="Тип метрики"
    )

    period: int = Field(
        default=30, ge=1, le=10000, description="Період аналізу у хвилинах"
    )


class DnsLookupRequest(BaseModel):
    domain: str = Field(
        ..., min_length=1, max_length=253, description="Доменне ім'я сервісу"
    )

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        value = value.strip().lower().rstrip(".")

        if not re.fullmatch(
            r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
            r"(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+",
            value,
        ):
            raise ValueError("Некоректне доменне ім'я")

        return value


class ServiceRestartRequest(BaseModel):
    """Запит для пошуку даних у документації."""

    service_name: str = Field(min_length=1, description="Назва сервісу")
    reason: str = Field(min_length=10, description="Причина перезавантаження")

    @field_validator("reason", "service_name")
    @classmethod
    def validate_not_blank(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Значення не може бути пустим")

        return value


class ToolResult(BaseModel):
    status: Literal["success", "error"]
    data: Any = None
    error: str | None = None

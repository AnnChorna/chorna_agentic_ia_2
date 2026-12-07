import concurrent.futures
import json
from datetime import datetime, timezone
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from langchain_core.tools import tool
from langchain_tavily import TavilySearch

from config import Config
from models import (
    SearchRequest,
    ServiceLogRequest,
    ServiceLog,
    LOG_PATTERN,
    GenerateReportRequest,
    FileTreeRequest,
    DocumentationSearchRequest,
    ServiceRestartRequest,
    ServiceStatusRequest,
    MetricsQueryRequest,
    DnsLookupRequest,
    ToolResult,
)
from rag import retrieve_documents
from utils import build_file_tree


@lru_cache(maxsize=1)
def get_search_tool():
    return TavilySearch(max_results=3)


def tool_success(data: Any) -> str:
    return ToolResult(
        status="success",
        data=data,
    ).model_dump_json(exclude_none=True)


def tool_error(error: str | Exception) -> str:
    return ToolResult(
        status="error",
        error=str(error),
    ).model_dump_json(exclude_none=True)


@tool(args_schema=SearchRequest)
def parallel_search(queries: list[str]) -> str:
    """Search multiple independent queries in parallel. Allowed number of queries: min = 1, max = 10."""
    search_tool = get_search_tool()

    def search(query):
        try:
            return {"query": query, "result": search_tool.invoke({"query": query})}
        except Exception as e:
            return {"query": query, "error": str(e)}

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        return tool_success(list(executor.map(search, queries)))


@tool(args_schema=ServiceLogRequest)
def get_service_logs(
    path: str,
    timestampGte: datetime = None,
    timestampLte: datetime = None,
    search: str = None,
    serviceNameIn=None,
    levelIn=None,
) -> str:
    """Читає, парсить та фільтрує системні логи. На вхід приймає відносний шлях"""
    try:
        file_path = Path(path)

        if not file_path.is_absolute():
            file_path = Path(Config.PLAYGROUND_PATH) / file_path

        if not file_path.is_file():
            return tool_error(f"Error: файл не знайдено: {file_path}")

        # Нормалізація дат до UTC
        def normalize(dt: datetime) -> datetime:
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)

        timestampGte = normalize(timestampGte) if timestampGte else None
        timestampLte = normalize(timestampLte) if timestampLte else None

        logs = []

        for line in file_path.read_text(encoding="utf-8").splitlines():
            match = LOG_PATTERN.match(line)

            if not match:
                continue

            log = ServiceLog.model_validate(match.groupdict())
            timestamp = normalize(log.timestamp)

            if timestampGte and timestamp < timestampGte:
                continue

            if timestampLte and timestamp > timestampLte:
                continue

            if serviceNameIn is not None and log.service_name not in serviceNameIn:
                continue

            if levelIn is not None and log.level not in levelIn:
                continue

            if search and search.casefold() not in log.message.casefold():
                continue

            logs.append(log)

        return tool_success(logs)

    except Exception as e:
        return tool_error(f"Помилка: {type(e).__name__}: {e}")


@tool(args_schema=GenerateReportRequest)
def generate_incident_report(path: str, content: str) -> str:
    """Збереження файлу зі звітом по інцидентах (txt)"""
    try:
        base = Path(os.environ.get("BASE_PATH", Path.cwd())).resolve()
        file = (base / path).resolve()

        if not file.is_relative_to(base):
            return tool_error(f"Помилка: недозволений шлях {path}")

        if file.exists():
            return tool_error("Помилка: файл уже існує")

        if file.suffix.lower() != ".txt":
            return tool_error("Помилка: формат не підтримується")

        file.parent.mkdir(parents=True, exist_ok=True)

        file.write_text(content, encoding="utf-8")

        return tool_success(f"Файл створено: {file}")

    except Exception as e:
        return tool_error(f"Помилка: {type(e).__name__}: {e}")


@tool(args_schema=FileTreeRequest)
def get_file_tree(path: str = None, prefix: str = "") -> str:
    """Повертає ієрархічну структуру файлів та директорій."""

    base_path = Path(Config.PLAYGROUND_PATH).resolve()
    target_path = (base_path / (path or ".")).resolve()

    if not target_path.is_relative_to(base_path):
        return tool_error("Error: доступ за межами робочої директорії заборонено")

    if not target_path.is_dir():
        return tool_error(f"Error: папку не знайдено: {target_path}")

    return tool_success(build_file_tree(target_path, prefix))


@tool(args_schema=DocumentationSearchRequest)
def search_knowledge(query: str, k: int = 5) -> str:
    """
    Виконує семантичний пошук у внутрішній документації мікросервісів.
    Використовуй для пошуку інформації про архітектуру, конфігурацію, API-контракти, залежності.
    """
    try:
        documents = retrieve_documents(query, k)
        return tool_success(documents)
    except Exception as e:
        return tool_error(e)


SERVICE_STATUSES = {
    "api-service": {
        "status": "active",
        "replicas": 3,
        "healthy_replicas": 2,
        "uptime_seconds": 86400,
    },
    "notification-service": {
        "status": "healthy",
        "replicas": 2,
        "healthy_replicas": 2,
        "uptime_seconds": 172800,
    },
}


@tool(args_schema=ServiceStatusRequest)
def service_status(service_name: str) -> str:
    """Перевіряє стан сервісу."""

    status = SERVICE_STATUSES.get(service_name)

    if status is None:
        return tool_error(f"Service {service_name} not found")

    return tool_success(
        {
            "service": service_name,
            **status,
        }
    )


SERVICE_METRICS = {
    "api-service": {
        "cpu": [72, 78, 85, 91, 96, 98],
        "ram": [65, 70, 78, 82, 87, 92],
        "requests_per_second": [120, 150, 230, 310, 450, 480],
        "runners": [10, 12, 15, 14, 12, 10],
        "errors": [0, 0, 0, 2, 0, 0],
    },
    "notification-service": {
        "cpu": [20, 25, 30, 28, 32, 29],
        "ram": [40, 42, 41, 43, 45, 44],
        "requests_per_second": [50, 55, 48, 60, 52, 58],
        "runners": [10, 12, 15, 14, 12, 10],
        "errors": [1, 0, 0, 0, 0, 0],
    },
}


@tool(args_schema=MetricsQueryRequest)
def metrics_query(
    service: str,
    metric: str,
    period: int = 30,
) -> str:
    """Отримує метрики сервісу за вказаний період."""

    metrics = SERVICE_METRICS.get(service)

    if metrics is None:
        return tool_error(f"Service {service} not found")

    values = metrics.get(metric)

    if not values:
        return tool_error(f"No data for metric {metric}")

    return tool_success(
        {
            "service": service,
            "metric": metric,
            "period_minutes": period,
            "min": min(values),
            "max": max(values),
            "avg": round(sum(values) / len(values), 2),
            "values": values,
        }
    )


DNS_RECORDS = {
    "api-service.internal": ["10.0.0.10"],
    "notification-service.internal": ["10.0.0.11"],
    "postgres.internal": ["10.0.0.20"],
    "kafka.internal": ["10.0.0.30"],
}


@tool(args_schema=DnsLookupRequest)
def dns_lookup(domain: str) -> str:
    """Перевіряє DNS-розрішення доменного імені."""

    addresses = DNS_RECORDS.get(domain, [])

    return tool_success(
        {
            "domain": domain,
            "status": "NOERROR" if addresses else "NXDOMAIN",
            "resolved": bool(addresses),
            "addresses": addresses,
            "ttl": 300 if addresses else None,
        }
    )


@tool(args_schema=ServiceRestartRequest)
def service_restart(service_name: str, reason: str) -> str:
    """Виконує перезапуску сервісу."""

    return tool_success(
        {
            "service": service_name,
            "reason": reason,
            "status": "restarted",
            "mock": True,
        }
    )


tools = [
    parallel_search,
    get_file_tree,
    get_service_logs,
    generate_incident_report,
    search_knowledge,
    service_status,
    metrics_query,
    dns_lookup,
    service_restart,
]
tool_registry = {tool.name: tool for tool in tools}
tool_descriptions = json.dumps(
    [
        {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.args_schema.model_json_schema(),
        }
        for tool in tools
    ],
    ensure_ascii=False,
    indent=2,
)

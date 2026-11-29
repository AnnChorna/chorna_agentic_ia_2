import concurrent.futures
import json
from datetime import datetime, timezone
import os
from pathlib import Path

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
)
from rag import retrieve_documents
from utils import build_file_tree

search_tool = TavilySearch(max_results=3)


@tool(args_schema=SearchRequest)
def parallel_search(queries: list[str]) -> list:
    """Search multiple independent queries in parallel. Allowed number of queries: min = 1, max = 10."""

    def search(query):
        try:
            return {"query": query, "result": search_tool.invoke({"query": query})}
        except Exception as e:
            return {"query": query, "error": str(e)}

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        return list(executor.map(search, queries))


@tool(args_schema=ServiceLogRequest)
def get_service_logs(
    path: str,
    timestampGte: datetime = None,
    timestampLte: datetime = None,
    search: str = None,
    serviceNameIn=None,
    levelIn=None,
) -> list[ServiceLog]:
    """Читає, парсить та фільтрує системні логи. На вхід приймає відносний шлях"""
    try:
        file_path = Path(path)

        if not file_path.is_absolute():
            file_path = Path(Config.PLAYGROUND_PATH) / file_path

        if not file_path.is_file():
            return f"Error: файл не знайдено: {file_path}"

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

        return logs

    except Exception as e:
        return f"Помилка: {type(e).__name__}: {e}"


@tool(args_schema=GenerateReportRequest)
def generate_incident_report(path: str, content: str) -> str:
    """Збереження файлу зі звітом по інцидентах (txt)"""
    try:
        base = Path(os.environ.get("BASE_PATH", Path.cwd())).resolve()
        file = (base / path).resolve()

        if not file.is_relative_to(base):
            return f"Помилка: недозволений шлях {path}"

        if file.exists():
            return "Помилка: файл уже існує"

        if file.suffix.lower() != ".txt":
            return "Помилка: формат не підтримується"

        file.parent.mkdir(parents=True, exist_ok=True)

        file.write_text(content, encoding="utf-8")

        return f"Файл створено: {file}"

    except Exception as e:
        return f"Помилка: {type(e).__name__}: {e}"


@tool(args_schema=FileTreeRequest)
def get_file_tree(path: str = None, prefix: str = "") -> str:
    """Повертає ієрархічну структуру файлів та директорій."""

    base_path = Path(Config.PLAYGROUND_PATH).resolve()
    target_path = (base_path / (path or ".")).resolve()

    if not target_path.is_relative_to(base_path):
        return "Error: доступ за межами робочої директорії заборонено"

    if not target_path.is_dir():
        return f"Error: папку не знайдено: {target_path}"

    return build_file_tree(target_path, prefix)


@tool(args_schema=DocumentationSearchRequest)
def search_knowledge(query: str, k: int = 5) -> list[dict]:
    """
    Виконує семантичний пошук у внутрішній документації мікросервісів.
    Використовуй для пошуку інформації про архітектуру, конфігурацію, API-контракти, залежності.
    """

    return retrieve_documents(query, k)


tools = [
    parallel_search,
    get_file_tree,
    get_service_logs,
    generate_incident_report,
    search_knowledge,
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

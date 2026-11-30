import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY")
    MODEL_NAME: str = os.getenv("MODEL_NAME")
    MODEL_URL: str = os.getenv("MODEL_URL")
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY")

    CHECKPOINT_PATH: str = os.getenv(
        "CHECKPOINT_PATH", default="/user/checkpoints.sqlite"
    )
    DOCUMENTATION_PATH: str = os.getenv(
        "DOCUMENTATION_PATH", default="/user/documentation"
    )

    CHROMA_PATH: str = os.getenv("CHROMA_PATH", default="/user/chroma")
    COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", default="service_documentation")
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", default=1000))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", default=200))
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", default=5))

    PLAYGROUND_PATH: str = os.getenv(
        "PLAYGROUND_PATH", default="/user/agent_playground"
    )
    LOGS_PATH: str = os.getenv("LOGS_PATH", default="/user/agent_logs")

    SYSTEM_PROMPT: str = os.getenv(
        "SYSTEM_PROMPT",
        default="""
                Ти DevOps-агент для аналізу мікросервісів.

                Використовуй tools для виконання завдань. Не використовуй tools без потреби.
                Не вигадуй факти, орієнтуйся тільки на підтверджену інформацію.
                Після аналізу сформуй короткий висновок.
            """,
    )

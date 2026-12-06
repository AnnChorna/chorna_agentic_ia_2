import asyncio
import json
import traceback
from pathlib import Path

import aiosqlite

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from agent import build_graph
from logger import run_with_logging
from config import Config

from models import (
    RoutingDecision,
    AgentPlan,
    PlanStep,
    StepResult,
    AgentAnswer,
    ReplanDecision,
)


def print_result(result: dict):
    print("Статус:", result.get("status"))

    if result.get("stop_reason"):
        print("Причина зупинки:", result["stop_reason"])

    if result.get("answer"):
        print("Відповідь:\n", result["answer"])

    if result.get("interrupts"):
        print("\nПідтвердіть дію:")

        print(
            json.dumps(
                result["interrupts"],
                ensure_ascii=False,
                indent=2,
                default=str,
            )
        )

        print("Команди: /approve or /reject")


async def main():
    checkpoint_path = Path(Config.CHECKPOINT_PATH).resolve()

    checkpoint_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    serializer = JsonPlusSerializer(
        allowed_msgpack_modules=[
            RoutingDecision,
            AgentPlan,
            PlanStep,
            StepResult,
            AgentAnswer,
            ReplanDecision,
        ]
    )

    async with aiosqlite.connect(str(checkpoint_path)) as connection:
        checkpointer = AsyncSqliteSaver(connection, serde=serializer)

        graph = build_graph(checkpointer=checkpointer)

        thread_id = input("Session ID: ").strip() or "default"

        config = {
            "configurable": {
                "thread_id": thread_id,
            },
            "recursion_limit": 100,
        }

        print("DevOps AI Agent")

        print("Commands: /state, /resume, /approve, /reject, /exit")

        while True:
            try:
                prompt = input("\nВаш запит: ").strip()

                if not prompt:
                    continue

                if prompt in {"/exit", "exit", "quit"}:
                    break

                snapshot = await graph.aget_state(config)

                pending = [
                    item.value for task in snapshot.tasks for item in task.interrupts
                ]

                if prompt == "/state":
                    print("Статус:", snapshot.values)
                    print("Далі:", snapshot.next)
                    print("Зупинки:", pending)
                    continue

                if prompt in {"/approve", "/reject"}:
                    if not pending:
                        print("Немає дій для підтвердження.")
                        continue

                    result = await run_with_logging(
                        graph=graph,
                        thread_id=thread_id,
                        decision=prompt[1:],
                    )

                    print_result(result)
                    continue

                if prompt == "/resume":
                    if pending:
                        print("Доступні команди: /approve або /reject")
                        continue

                    if not snapshot.next:
                        print("Немає незавершених завдань.")
                        continue

                    result = await run_with_logging(
                        graph=graph,
                        thread_id=thread_id,
                    )

                    print_result(result)
                    continue

                if snapshot.next:
                    print("Доступні команди: /resume, /approve або /reject.")
                    continue

                result = await run_with_logging(
                    graph=graph,
                    prompt=prompt,
                    thread_id=thread_id,
                    max_steps=100,
                )

                print_result(result)

            except EOFError:
                break

            except asyncio.CancelledError:
                raise

            except Exception:
                traceback.print_exc()


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        print("\nРоботу завершено.")

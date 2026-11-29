import asyncio

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from agent import build_graph
from logger import run_with_logging
from config import Config


async def main():
    async with AsyncSqliteSaver.from_conn_string(
        Config.CHECKPOINT_PATH
    ) as checkpointer:
        graph = build_graph(checkpointer=checkpointer)

        thread_id = input("Session ID: ").strip() or "default"

        print("DevOps AI Agent")
        print("Commands: /state, /resume, /exit")

        config = {
            "configurable": {
                "thread_id": thread_id,
            },
            "recursion_limit": 100,
        }

        while True:
            try:
                prompt = input("\nВаш запит: ").strip()

                if not prompt:
                    continue

                if prompt in {"/exit", "exit", "quit"}:
                    break

                if prompt == "/state":
                    snapshot = await graph.aget_state(config)

                    print("Статус:", snapshot.values)
                    print("Наступний крок:", snapshot.next)
                    continue

                if prompt == "/resume":
                    snapshot = await graph.aget_state(config)

                    if not snapshot.next:
                        print("Немає незавершеного виконання.")
                        continue

                    result = await graph.ainvoke(
                        None,
                        config=config,
                    )

                    print(result.get("answer"))
                    continue

                snapshot = await graph.aget_state(config)

                if snapshot.next:
                    print("Є незавершене завдання. Використай /resume.")
                    continue

                result = await run_with_logging(
                    graph=graph,
                    prompt=prompt,
                    thread_id=thread_id,
                    max_steps=20
                )

                print(result.get("answer"))

            except (KeyboardInterrupt, EOFError):
                break

            except Exception as exc:
                print(f"Error: {exc}")


if __name__ == "__main__":
    asyncio.run(main())

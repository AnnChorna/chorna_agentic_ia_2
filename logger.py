import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.messages import HumanMessage, AIMessage

from config import Config


class TrajectoryLogger:
    """Логування траєкторії виконання агента."""

    def __init__(self):
        self.steps = []
        self.start_time = time.monotonic()

    def log_step(
        self,
        step_num: int,
        node: str,
        input_data: str,
        output_data: str,
        tool_calls: list = None,
    ):
        self.steps.append(
            {
                "step": step_num,
                "node": node,
                "input": input_data,
                "output": output_data,
                "tool_calls": tool_calls or [],
                "timestamp": datetime.now(tz=timezone.utc).isoformat(),
                "elapsed_ms": int((time.monotonic() - self.start_time) * 1000),
            }
        )

    def save(self, filepath: str, append: bool = False):
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        steps = []
        total_time_ms = int((time.monotonic() - self.start_time) * 1000)

        if append and path.exists() and path.stat().st_size > 0:
            with path.open("r", encoding="utf-8") as f:
                previous = json.load(f)

            steps = previous.get("trajectory", [])
            total_time_ms += previous.get("total_time_ms", 0)

        offset = len(steps)

        steps.extend(
            {**step, "step": offset + i} for i, step in enumerate(self.steps, start=1)
        )

        with path.open("w", encoding="utf-8") as f:
            json.dump(
                {
                    "total_steps": len(steps),
                    "total_time_ms": total_time_ms,
                    "trajectory": steps,
                },
                f,
                ensure_ascii=False,
                indent=2,
            )


async def run_with_logging(
    graph,
    thread_id: str,
    prompt: str,
    max_steps: int = 5,
    timeout: float = 30,
    trajectory_path: str = None,
):
    logger = TrajectoryLogger()

    state = {
        "messages": [HumanMessage(content=prompt)],
        "answer": None,
        "step_count": 0,
        "max_steps": max_steps,
        "status": "running",
        "stop_reason": None,
    }

    previous_output = prompt

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "recursion_limit": 100,
    }

    try:
        async with asyncio.timeout(timeout):
            async for event in graph.astream(
                state, config=config, stream_mode="updates"
            ):
                for node, output in event.items():
                    logger.log_step(
                        step_num=len(logger.steps) + 1,
                        node=node,
                        input_data=previous_output,
                        output_data=str(output),
                        tool_calls=[
                            call
                            for msg in output.get("messages", [])
                            if isinstance(msg, AIMessage)
                            for call in msg.tool_calls
                        ],
                    )

                    previous_output = str(output)

                    state.update(
                        {
                            k: v
                            for k, v in output.items()
                            if k in ("answer", "status", "stop_reason")
                        }
                    )

        if state["status"] == "running":
            state["status"] = "completed"

    except TimeoutError:
        state.update(status="timeout", stop_reason=f"Timeout after {timeout}s")

    except Exception as e:
        state.update(status="error", stop_reason=f"{type(e).__name__}: {e}")

    finally:
        if not trajectory_path:
            trajectory_path = f"/trajectory-{thread_id}.json"
        logger.save(Config.LOGS_PATH + trajectory_path, append=True)

    return {
        **(state["answer"] or {}),
        "status": state["status"],
        "stop_reason": state["stop_reason"],
        "steps": len(logger.steps),
        "trajectory": logger.steps,
    }

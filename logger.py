import asyncio
import json
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.messages import HumanMessage, AIMessage
from langgraph.types import Command, Overwrite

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
    prompt: str | None = None,
    max_steps: int = 20,
    timeout: float = 180,
    trajectory_path: str | None = None,
    decision: str | None = None,
):
    logger = TrajectoryLogger()

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "recursion_limit": 100,
    }

    if decision is not None:
        graph_input = Command(resume=decision)

    elif prompt is None:
        graph_input = None

    else:
        graph_input = {
            "messages": [HumanMessage(content=prompt)],
            "routing": None,
            "initial_plan": None,
            "plan": None,
            "completed_steps": Overwrite([]),
            "answer": None,
            "step_count": 0,
            "replan_count": 0,
            "max_steps": max_steps,
            "status": "running",
            "stop_reason": None,
        }

    previous_output = prompt or decision or "resume"

    status = None
    stop_reason = None
    pending = []

    try:
        async with asyncio.timeout(timeout):
            async for event in graph.astream(
                graph_input,
                config=config,
                stream_mode="updates",
            ):
                for node, output in event.items():
                    if node == "__interrupt__":
                        pending = [item.value for item in output]

                        status = "awaiting_approval"

                        logger.log_step(
                            step_num=len(logger.steps) + 1,
                            node=node,
                            input_data=previous_output,
                            output_data=str(pending),
                        )

                        continue

                    if not isinstance(output, dict):
                        continue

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

    except TimeoutError:
        status = "timeout"
        stop_reason = f"Timeout after {timeout}s"

    except asyncio.CancelledError:
        raise

    except Exception as exc:
        status = "error"
        stop_reason = f"{type(exc).__name__}: {exc}"
        traceback.print_exc()

    finally:
        path = (
            Path(trajectory_path)
            if trajectory_path
            else Path(Config.LOGS_PATH) / f"trajectory-{thread_id}.json"
        )

        logger.save(str(path), append=True)

    snapshot = await graph.aget_state(config)

    state = snapshot.values

    pending = [item.value for task in snapshot.tasks for item in task.interrupts]

    if pending and status not in {"error", "timeout"}:
        status = "awaiting_approval"

    return {
        **(state.get("answer") or {}),
        "status": status or state.get("status"),
        "stop_reason": stop_reason or state.get("stop_reason"),
        "steps": len(logger.steps),
        "trajectory": logger.steps,
        "interrupts": pending,
        "next": snapshot.next,
    }

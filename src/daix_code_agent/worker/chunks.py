import logging

from temporalio import activity

from daix_code_agent.worker.request import post_json


def post_chunk(seq: int, text: str) -> None:
    info = activity.info()
    path = f"/internal/agent/runs/{info.workflow_run_id}/chunks"
    data = {"attempt": info.attempt, "seq": seq, "text": text}
    try:
        post_json(path, data)
    except (OSError, ValueError) as exc:
        logging.getLogger(__name__).warning(
            "Stream callback failed for run %s at chunk %s: %s",
            info.workflow_run_id, seq, exc,
        )

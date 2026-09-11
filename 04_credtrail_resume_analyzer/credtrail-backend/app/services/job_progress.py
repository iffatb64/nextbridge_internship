"""Development-only in-memory job progress tracking.

This store is intentionally not durable. It works only within one FastAPI
process. Multiple Uvicorn workers will each have a separate in-memory store.
A production-ready implementation must use a database or external job queue.
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Literal

JobStatus = Literal["pending", "running", "completed", "failed"]
JobStage = Literal[
    "resume_uploaded",
    "text_extracted",
    "parsing_resume",
    "parsing_job",
    "matching",
    "preparing_result",
    "completed",
]

STAGE_LABELS: dict[str, str] = {
    "resume_uploaded": "Resume uploaded",
    "text_extracted": "Text extracted",
    "parsing_resume": "Parsing resume information...",
    "parsing_job": "Parsing job description",
    "matching": "Comparing skills and requirements",
    "preparing_result": "Preparing final analysis",
    "completed": "Analysis completed",
}

STAGE_ORDER: list[JobStage] = [
    "resume_uploaded",
    "text_extracted",
    "parsing_resume",
    "parsing_job",
    "matching",
    "preparing_result",
    "completed",
]

PROGRESS_BY_STAGE: dict[str, int] = {
    "resume_uploaded": 5,
    "text_extracted": 30,
    "parsing_resume": 45,
    "parsing_job": 60,
    "matching": 80,
    "preparing_result": 95,
    "completed": 100,
}

RESULT_RETENTION_SECONDS = 300  # Keep completed/failed jobs for 5 minutes.


@dataclass
class JobState:
    job_id: str
    stage_id: JobStage
    status: JobStatus
    message: str
    progress_percentage: int
    error: str | None = None
    result: Any | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    expires_at: float | None = None

    @property
    def current_stage(self) -> str:
        return STAGE_LABELS[self.stage_id]

    @property
    def elapsed_seconds(self) -> int:
        return int(time.time() - self.created_at)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "current_stage": self.current_stage,
            "message": self.message,
            "progress_percentage": self.progress_percentage,
            "error": self.error,
            "result": self.result,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "elapsed_seconds": self.elapsed_seconds,
        }


class JobProgressStore:
    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}
        self._lock = threading.Lock()

    def _cleanup_unlocked(self) -> None:
        """Remove expired jobs while the lock is held."""
        now = time.time()
        expired_job_ids = [
            job_id
            for job_id, state in self._jobs.items()
            if state.expires_at is not None and state.expires_at <= now
        ]
        for job_id in expired_job_ids:
            self._jobs.pop(job_id, None)

    def _snapshot_state(self, state: JobState) -> dict[str, Any]:
        return state.to_dict()

    def _validate_stage(self, stage_id: str) -> JobStage:
        if stage_id not in STAGE_LABELS:
            raise ValueError(f"Unknown stage: {stage_id}")
        return stage_id  # type: ignore[return-value]

    def _validate_transition(
        self,
        current_stage: JobStage,
        next_stage: JobStage,
        current_status: JobStatus,
        next_status: JobStatus | None,
    ) -> None:
        if current_status in {"completed", "failed"} and next_status == "running":
            raise ValueError("Cannot transition a completed or failed job back to running.")

        current_index = STAGE_ORDER.index(current_stage)
        next_index = STAGE_ORDER.index(next_stage)

        if next_index < current_index:
            raise ValueError("Cannot move job progress backward.")

    def create_job(
        self,
        *,
        stage_id: str = "resume_uploaded",
        status: JobStatus = "pending",
        message: str = "Awaiting analysis",
    ) -> dict[str, Any]:
        with self._lock:
            self._cleanup_unlocked()
            job_id = str(uuid.uuid4())
            active_stage = self._validate_stage(stage_id)
            state = JobState(
                job_id=job_id,
                stage_id=active_stage,
                status=status,
                message=message,
                progress_percentage=PROGRESS_BY_STAGE[active_stage],
            )
            self._jobs[job_id] = state
            return self._snapshot_state(state)

    def get_job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            self._cleanup_unlocked()
            state = self._jobs.get(job_id)
            if state is None:
                raise KeyError(job_id)
            return self._snapshot_state(state)

    def update_stage(
        self,
        job_id: str,
        *,
        stage_id: str,
        message: str,
        status: JobStatus | None = None,
        error: str | None = None,
        result: Any | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            self._cleanup_unlocked()
            state = self._jobs.get(job_id)
            if state is None:
                raise KeyError(job_id)

            next_stage = self._validate_stage(stage_id)
            next_status = status if status is not None else state.status
            self._validate_transition(
                state.stage_id,
                next_stage,
                state.status,
                next_status,
            )

            state.stage_id = next_stage
            state.message = message
            state.progress_percentage = PROGRESS_BY_STAGE[next_stage]
            if status is not None:
                state.status = status
            if error is not None:
                state.error = error
            if result is not None:
                state.result = result
            state.updated_at = time.time()
            if state.status in {"completed", "failed"} and state.expires_at is None:
                state.expires_at = state.updated_at + RESULT_RETENTION_SECONDS
            return self._snapshot_state(state)

    def mark_running(self, job_id: str, *, stage_id: str, message: str) -> dict[str, Any]:
        return self.update_stage(
            job_id,
            stage_id=stage_id,
            message=message,
            status="running",
        )

    def mark_completed(self, job_id: str, *, result: Any) -> dict[str, Any]:
        with self._lock:
            self._cleanup_unlocked()
            state = self._jobs.get(job_id)
            if state is None:
                raise KeyError(job_id)
            self._validate_transition(
                state.stage_id,
                "completed",
                state.status,
                "completed",
            )
            state.stage_id = "completed"
            state.status = "completed"
            state.message = "Analysis completed successfully."
            state.progress_percentage = PROGRESS_BY_STAGE["completed"]
            state.error = None
            state.result = result
            state.updated_at = time.time()
            state.expires_at = state.updated_at + RESULT_RETENTION_SECONDS
            return self._snapshot_state(state)

    def mark_failed(self, job_id: str, *, error: str) -> dict[str, Any]:
        with self._lock:
            self._cleanup_unlocked()
            state = self._jobs.get(job_id)
            if state is None:
                raise KeyError(job_id)
            if state.status == "completed":
                raise ValueError("Cannot fail a completed job.")
            state.status = "failed"
            state.message = "Analysis failed."
            state.error = error
            state.result = None
            state.updated_at = time.time()
            state.expires_at = state.updated_at + RESULT_RETENTION_SECONDS
            return self._snapshot_state(state)


job_progress_store = JobProgressStore()

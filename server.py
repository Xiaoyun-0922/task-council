#!/usr/bin/env python3
"""
Task-driven local platform server.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path

from flask import Flask, jsonify, render_template, request

try:
    from flask_socketio import SocketIO, emit
    SOCKETIO_AVAILABLE = True
except ModuleNotFoundError:
    SOCKETIO_AVAILABLE = False
    class SocketIO:  # type: ignore[override]
        def __init__(self, app, cors_allowed_origins="*", async_mode="threading"):
            self.app = app

        def emit(self, *_args, **_kwargs):
            return None

        def on(self, _event_name):
            def decorator(func):
                return func

            return decorator

        def run(self, app, host="127.0.0.1", port=5000, debug=False, allow_unsafe_werkzeug=True):
            app.run(host=host, port=port, debug=debug)

    def emit(*_args, **_kwargs):  # type: ignore[override]
        return None

from task_llm import StageLLMClient, build_llm_client, load_api_defaults, require_api_key
from task_session import TaskSession
from task_storage import TaskStorage
from task_workflows import MODE_DEFINITIONS

app = Flask(__name__)
app.config["SECRET_KEY"] = "task-platform-secret"
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")


def _load_platform_defaults() -> dict:
    defaults = load_api_defaults()
    return defaults


DEFAULTS = _load_platform_defaults()
storage = TaskStorage(Path(DEFAULTS["data_dir"]))
active_sessions: dict[str, TaskSession] = {}
active_threads: dict[str, threading.Thread] = {}


def make_llm_runtime() -> StageLLMClient:
    api_key = require_api_key()
    defaults = load_api_defaults()
    client = build_llm_client(defaults["base_url"], api_key)
    return StageLLMClient(client, defaults)


def setup_session_callbacks(session: TaskSession):
    def on_stage_start(task, stage):
        socketio.emit(
            "stage_start",
            {
                "task_id": task.id,
                "mode": task.mode,
                "stage": stage,
                "status": task.status,
            },
        )

    def on_stage_result(task, event, memory_entries, artifact):
        socketio.emit(
            "stage_result",
            {
                "task_id": task.id,
                "current_stage": task.current_stage,
                "status": task.status,
                "event": event.to_dict(),
                "memory_entries": [entry.to_dict() for entry in memory_entries],
                "artifact": artifact.to_dict() if artifact else None,
            },
        )

    def on_status(task):
        socketio.emit(
            "task_status",
            {
                "task_id": task.id,
                "current_stage": task.current_stage,
                "status": task.status,
            },
        )

    session.on_stage_start = on_stage_start
    session.on_stage_result = on_stage_result
    session.on_status = on_status


@app.route("/")
def index():
    return render_template("index.html", socket_enabled=SOCKETIO_AVAILABLE)


@app.route("/api/modes")
def get_modes():
    return jsonify({"modes": MODE_DEFINITIONS})


@app.route("/api/workspaces")
def list_workspaces():
    return jsonify({"workspaces": [workspace.to_dict() for workspace in storage.list_workspaces()]})


@app.route("/api/workspaces", methods=["POST"])
def create_workspace():
    payload = request.json or {}
    workspace = storage.create_workspace(
        name=payload["name"],
        mode_default=payload.get("mode_default", "research"),
        tags=payload.get("tags", []),
    )
    return jsonify(workspace.to_dict())


@app.route("/api/tasks")
def list_tasks():
    workspace_id = request.args.get("workspace_id", "").strip()
    if not workspace_id:
        return jsonify({"tasks": []})
    tasks = [task.to_dict() for task in storage.list_tasks(workspace_id)]
    return jsonify({"tasks": tasks})


@app.route("/api/tasks", methods=["POST"])
def create_task():
    payload = request.json or {}
    task = storage.create_task(
        workspace_id=payload["workspace_id"],
        mode=payload["mode"],
        title=payload["title"],
        goal=payload["goal"],
        constraints=payload.get("constraints", []),
        deliverable_type=payload["deliverable_type"],
    )
    return jsonify(task.to_dict())


@app.route("/api/tasks/<task_id>")
def get_task(task_id: str):
    workspace_id = storage.find_workspace_id_for_task(task_id)
    task = storage.load_task(task_id, workspace_id)
    return jsonify(task.to_dict())


@app.route("/api/tasks/<task_id>/start", methods=["POST"])
def start_task(task_id: str):
    workspace_id = storage.find_workspace_id_for_task(task_id)
    task = storage.load_task(task_id, workspace_id)

    if task.status in {"completed", "stopped"}:
        return jsonify({"error": f"Task is already {task.status}."}), 400
    existing_session = active_sessions.get(task_id)
    if existing_session and existing_session.is_running:
        return jsonify({"error": "Task is already running."}), 400

    try:
        llm_runtime = make_llm_runtime()
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 400

    session = TaskSession(storage=storage, llm_client=llm_runtime, task_id=task_id)
    setup_session_callbacks(session)
    active_sessions[task_id] = session

    def run_session():
        try:
            session.run_until_complete()
        finally:
            active_sessions.pop(task_id, None)
            active_threads.pop(task_id, None)

    thread = threading.Thread(target=run_session, daemon=True)
    active_threads[task_id] = thread
    thread.start()
    return jsonify({"status": "started", "task": task.to_dict()})


@app.route("/api/tasks/<task_id>/pause", methods=["POST"])
def pause_task(task_id: str):
    session = active_sessions.get(task_id)
    if not session:
        return jsonify({"error": "Task is not active."}), 400
    workspace_id = storage.find_workspace_id_for_task(task_id)
    task = storage.load_task(task_id, workspace_id)
    if task.status != "in_progress":
        return jsonify({"error": "Only in-progress tasks can be paused."}), 400
    session.pause()
    task.status = "paused"
    storage.save_task(task)
    socketio.emit("task_status", {"task_id": task.id, "current_stage": task.current_stage, "status": task.status})
    return jsonify({"status": "paused"})


@app.route("/api/tasks/<task_id>/resume", methods=["POST"])
def resume_task(task_id: str):
    session = active_sessions.get(task_id)
    if not session:
        return jsonify({"error": "Task is not active."}), 400
    workspace_id = storage.find_workspace_id_for_task(task_id)
    task = storage.load_task(task_id, workspace_id)
    if task.status != "paused":
        return jsonify({"error": "Only paused tasks can be resumed."}), 400
    session.resume()
    task.status = "in_progress"
    storage.save_task(task)
    socketio.emit("task_status", {"task_id": task.id, "current_stage": task.current_stage, "status": task.status})
    return jsonify({"status": "resumed"})


@app.route("/api/tasks/<task_id>/stop", methods=["POST"])
def stop_task(task_id: str):
    session = active_sessions.get(task_id)
    if not session:
        return jsonify({"error": "Task is not active."}), 400
    workspace_id = storage.find_workspace_id_for_task(task_id)
    task = storage.load_task(task_id, workspace_id)
    if task.status not in {"in_progress", "paused"}:
        return jsonify({"error": "Only in-progress or paused tasks can be stopped."}), 400
    session.stop()
    task.status = "stopped"
    storage.save_task(task)
    socketio.emit("task_status", {"task_id": task.id, "current_stage": task.current_stage, "status": task.status})
    return jsonify({"status": "stopped"})


@app.route("/api/tasks/<task_id>/memory")
def get_task_memory(task_id: str):
    workspace_id = storage.find_workspace_id_for_task(task_id)
    memory = storage.load_memory(task_id, workspace_id)
    return jsonify({"memory": [entry.to_dict() for entry in memory]})


@app.route("/api/tasks/<task_id>/artifacts")
def get_task_artifacts(task_id: str):
    workspace_id = storage.find_workspace_id_for_task(task_id)
    artifacts = storage.load_artifacts(task_id, workspace_id)
    return jsonify({"artifacts": [artifact.to_dict() for artifact in artifacts]})


@app.route("/api/tasks/<task_id>/transcript")
def get_task_transcript(task_id: str):
    workspace_id = storage.find_workspace_id_for_task(task_id)
    transcript = storage.load_transcript(task_id, workspace_id)
    return jsonify({"transcript": [event.to_dict() for event in transcript]})


@socketio.on("connect")
def handle_connect():
    emit("connected", {"ok": True})


@socketio.on("disconnect")
def handle_disconnect():
    return None


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000, debug=False, allow_unsafe_werkzeug=True)

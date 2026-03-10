import json
import os
import tempfile
import uuid
from datetime import datetime
from typing import Optional

_DATA_DIR = "/data" if os.path.isdir("/data") else os.path.dirname(os.path.abspath(__file__))
TASKS_FILE = os.path.join(_DATA_DIR, "tasks.json")

_cache: Optional[list] = None


def _load_from_disk() -> list:
    if not os.path.exists(TASKS_FILE):
        return []
    with open(TASKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_to_disk(tasks: list) -> None:
    dir_name = os.path.dirname(TASKS_FILE) or "."
    with tempfile.NamedTemporaryFile(
        "w", dir=dir_name, delete=False, suffix=".tmp", encoding="utf-8"
    ) as tmp:
        json.dump(tasks, tmp, ensure_ascii=False, indent=2)
        tmp_path = tmp.name
    os.replace(tmp_path, TASKS_FILE)


def get_tasks() -> list:
    global _cache
    if _cache is None:
        _cache = _load_from_disk()
    return list(_cache)


def get_task(task_id: str) -> Optional[dict]:
    return next((t for t in get_tasks() if t["id"] == task_id), None)


def create_task(
    title: str,
    description: str = "",
    priority: str = "medium",
    due_date: Optional[str] = None,
    tags: Optional[list] = None,
) -> dict:
    global _cache
    task = {
        "id": str(uuid.uuid4()),
        "title": title,
        "description": description,
        "priority": priority,
        "status": "pending",
        "due_date": due_date,
        "created_at": datetime.now().isoformat(),
        "tags": tags or [],
    }
    tasks = get_tasks()
    tasks.append(task)
    _cache = tasks
    _save_to_disk(tasks)
    return task


def update_task(task_id: str, **fields) -> Optional[dict]:
    global _cache
    tasks = get_tasks()
    for task in tasks:
        if task["id"] == task_id:
            allowed = {"title", "description", "priority", "status", "due_date", "tags"}
            for key, value in fields.items():
                if key in allowed:
                    task[key] = value
            _cache = tasks
            _save_to_disk(tasks)
            return task
    return None


def delete_task(task_id: str) -> bool:
    global _cache
    tasks = get_tasks()
    new_tasks = [t for t in tasks if t["id"] != task_id]
    if len(new_tasks) == len(tasks):
        return False
    _cache = new_tasks
    _save_to_disk(new_tasks)
    return True


def clear_cache() -> None:
    global _cache
    _cache = None

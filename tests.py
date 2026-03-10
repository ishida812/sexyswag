"""
Tests for storage.py and ai_mock.py
Run: pytest tests.py -v
"""
import os
import json
import tempfile
import pytest

# ── Setup: redirect TASKS_FILE to a temp file ─────────────────────────────────
import storage as _storage_module

@pytest.fixture(autouse=True)
def temp_storage(tmp_path, monkeypatch):
    tmp_file = str(tmp_path / "tasks.json")
    monkeypatch.setattr(_storage_module, "TASKS_FILE", tmp_file)
    _storage_module.clear_cache()
    yield
    _storage_module.clear_cache()


# ── storage.py ────────────────────────────────────────────────────────────────

class TestGetTasks:
    def test_empty_when_no_file(self):
        assert _storage_module.get_tasks() == []

    def test_returns_list_after_create(self):
        _storage_module.create_task("Тест")
        tasks = _storage_module.get_tasks()
        assert len(tasks) == 1

    def test_cache_used_on_second_call(self, monkeypatch):
        _storage_module.create_task("Кэш")
        call_count = [0]
        original = _storage_module._load_from_disk
        def counting_load():
            call_count[0] += 1
            return original()
        monkeypatch.setattr(_storage_module, "_load_from_disk", counting_load)
        _storage_module.get_tasks()
        _storage_module.get_tasks()
        assert call_count[0] == 0  # cache hit, no disk reads


class TestCreateTask:
    def test_creates_task_with_required_fields(self):
        task = _storage_module.create_task("Купить молоко")
        assert task["title"] == "Купить молоко"
        assert task["status"] == "pending"
        assert task["priority"] == "medium"
        assert "id" in task
        assert "created_at" in task

    def test_persists_to_disk(self):
        _storage_module.create_task("Персист")
        _storage_module.clear_cache()
        tasks = _storage_module.get_tasks()
        assert len(tasks) == 1
        assert tasks[0]["title"] == "Персист"

    def test_creates_multiple_tasks(self):
        _storage_module.create_task("Задача 1")
        _storage_module.create_task("Задача 2")
        assert len(_storage_module.get_tasks()) == 2

    def test_unique_ids(self):
        t1 = _storage_module.create_task("А")
        t2 = _storage_module.create_task("Б")
        assert t1["id"] != t2["id"]

    def test_optional_fields(self):
        task = _storage_module.create_task(
            "Полная", description="Описание", priority="high",
            due_date="2026-12-31", tags=["работа"]
        )
        assert task["description"] == "Описание"
        assert task["priority"] == "high"
        assert task["due_date"] == "2026-12-31"
        assert task["tags"] == ["работа"]

    def test_tags_default_empty_list(self):
        task = _storage_module.create_task("Без тегов")
        assert task["tags"] == []


class TestGetTask:
    def test_returns_none_for_missing(self):
        assert _storage_module.get_task("nonexistent") is None

    def test_returns_task_by_id(self):
        task = _storage_module.create_task("Найди меня")
        found = _storage_module.get_task(task["id"])
        assert found["title"] == "Найди меня"


class TestUpdateTask:
    def test_updates_status(self):
        task = _storage_module.create_task("Обновить")
        updated = _storage_module.update_task(task["id"], status="done")
        assert updated["status"] == "done"

    def test_persists_update(self):
        task = _storage_module.create_task("Сохранить")
        _storage_module.update_task(task["id"], status="done")
        _storage_module.clear_cache()
        found = _storage_module.get_task(task["id"])
        assert found["status"] == "done"

    def test_returns_none_for_missing(self):
        result = _storage_module.update_task("ghost", status="done")
        assert result is None

    def test_ignores_unknown_fields(self):
        task = _storage_module.create_task("Безопасность")
        updated = _storage_module.update_task(task["id"], malicious="hack")
        assert "malicious" not in updated


class TestDeleteTask:
    def test_deletes_existing(self):
        task = _storage_module.create_task("Удалить")
        assert _storage_module.delete_task(task["id"]) is True
        assert _storage_module.get_task(task["id"]) is None

    def test_returns_false_for_missing(self):
        assert _storage_module.delete_task("ghost") is False

    def test_only_deletes_target(self):
        t1 = _storage_module.create_task("Остаться")
        t2 = _storage_module.create_task("Удалить")
        _storage_module.delete_task(t2["id"])
        tasks = _storage_module.get_tasks()
        assert len(tasks) == 1
        assert tasks[0]["id"] == t1["id"]


class TestAtomicWrite:
    def test_file_is_valid_json_after_write(self):
        _storage_module.create_task("Атомарность")
        with open(_storage_module.TASKS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert isinstance(data, list)


# ── ai_mock.py ────────────────────────────────────────────────────────────────

import ai_mock

class TestAiMockCreate:
    def test_creates_task_with_colon_syntax(self):
        result = ai_mock.process_command("Добавь задачу: купить хлеб")
        assert result["action"] == "created"
        assert "купить хлеб" in result["reply"]

    def test_creates_with_high_priority(self):
        result = ai_mock.process_command("Добавь срочно: встреча с клиентом")
        assert result["action"] == "created"
        task = _storage_module.get_task(result["task"]["id"])
        assert task["priority"] == "high"

    def test_creates_with_low_priority(self):
        result = ai_mock.process_command("Добавь потом: разобрать архив")
        assert result["action"] == "created"
        assert result["task"]["priority"] == "low"

    def test_empty_title_returns_no_action(self):
        result = ai_mock.process_command("Добавь задачу:")
        assert result["action"] is None


class TestAiMockList:
    def test_list_empty(self):
        result = ai_mock.process_command("Покажи список задач")
        assert result["action"] == "listed"
        assert "пуст" in result["reply"].lower()

    def test_list_with_tasks(self):
        _storage_module.create_task("Задача А")
        result = ai_mock.process_command("покажи все задачи")
        assert result["action"] == "listed"
        assert "1" in result["reply"]


class TestAiMockDelete:
    def test_deletes_by_title(self):
        _storage_module.create_task("молоко")
        result = ai_mock.process_command("удали молоко")
        assert result["action"] == "deleted"

    def test_delete_not_found(self):
        result = ai_mock.process_command("удали несуществующаязадача12345")
        assert result["action"] is None


class TestAiMockComplete:
    def test_completes_by_title(self):
        _storage_module.create_task("отчёт")
        result = ai_mock.process_command("отметь выполненной отчёт")
        assert result["action"] == "completed"
        task = _storage_module.get_task(result["task"]["id"])
        assert task["status"] == "done"


class TestAiMockUnknown:
    def test_unknown_command(self):
        result = ai_mock.process_command("привет как дела")
        assert result["action"] == "unknown"
        assert "reply" in result

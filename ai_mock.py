"""
AI mock module.
Parses natural language commands and maps them to task actions.
Designed so that replacing this with a real LLM (Claude API, OpenAI, Ollama)
requires only changing this file — the interface stays the same.
"""

import re
import storage


def process_command(user_input: str) -> dict:
    """
    Entry point. Returns:
    {
        "reply": str,          # human-readable response
        "action": str | None,  # what was done: created/deleted/completed/listed/unknown
        "task": dict | None,   # affected task if any
    }
    """
    text = user_input.strip().lower()

    if _matches(text, ["добав", "создай", "напомни", "новая задача", "поставь задачу"]):
        return _handle_create(user_input)

    if _matches(text, ["удали", "убери", "удалить", "убрать"]):
        return _handle_delete(text)

    if _matches(text, ["выполни", "заверши", "сделано", "готово", "отметь выполненной"]):
        return _handle_complete(text)

    if _matches(text, ["покажи", "список", "что есть", "задачи", "все задачи"]):
        return _handle_list()

    return {
        "reply": (
            "Я понимаю команды: «добавь задачу», «удали задачу», "
            "«отметь выполненной», «покажи список задач». "
            "Попробуй переформулировать."
        ),
        "action": "unknown",
        "task": None,
    }


# ── Handlers ──────────────────────────────────────────────────────────────────

def _handle_create(raw: str) -> dict:
    title = _extract_title(raw)
    if not title:
        return {
            "reply": "Не смог распознать название задачи. Попробуй: «Добавь задачу: купить молоко».",
            "action": None,
            "task": None,
        }
    priority = _extract_priority(raw)
    task = storage.create_task(title=title, priority=priority)
    return {
        "reply": f"✅ Задача «{task['title']}» добавлена с приоритетом {_priority_label(priority)}.",
        "action": "created",
        "task": task,
    }


def _handle_delete(text: str) -> dict:
    tasks = storage.get_tasks()
    match = _find_task_by_mention(text, tasks)
    if not match:
        return {
            "reply": "Не нашёл задачу для удаления. Укажи название точнее.",
            "action": None,
            "task": None,
        }
    storage.delete_task(match["id"])
    return {
        "reply": f"🗑️ Задача «{match['title']}» удалена.",
        "action": "deleted",
        "task": match,
    }


def _handle_complete(text: str) -> dict:
    tasks = storage.get_tasks()
    match = _find_task_by_mention(text, tasks)
    if not match:
        return {
            "reply": "Не нашёл задачу. Укажи название точнее.",
            "action": None,
            "task": None,
        }
    updated = storage.update_task(match["id"], status="done")
    return {
        "reply": f"✔️ Задача «{updated['title']}» отмечена как выполненная.",
        "action": "completed",
        "task": updated,
    }


def _handle_list() -> dict:
    tasks = storage.get_tasks()
    pending = [t for t in tasks if t["status"] == "pending"]
    done = [t for t in tasks if t["status"] == "done"]
    if not tasks:
        reply = "Список задач пуст. Добавь первую задачу!"
    else:
        lines = [f"📋 Всего задач: {len(tasks)} (активных: {len(pending)}, выполненных: {len(done)})"]
        for t in pending[:5]:
            lines.append(f"  • {t['title']} [{_priority_label(t['priority'])}]")
        if len(pending) > 5:
            lines.append(f"  … и ещё {len(pending) - 5}")
        reply = "\n".join(lines)
    return {
        "reply": reply,
        "action": "listed",
        "task": None,
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _matches(text: str, keywords: list) -> bool:
    return any(kw in text for kw in keywords)


def _extract_title(raw: str) -> str:
    # Try "добавь задачу: <title>" or "добавь: <title>"
    match = re.search(r"[:：]\s*(.*)", raw)
    if match:
        candidate = match.group(1).strip()
        if candidate:
            return candidate
        return ""
    # Fallback: strip known command words
    stopwords = [
        "добавь", "добавить", "создай", "создать", "напомни", "напоминание",
        "задачу", "задача", "новую", "новая", "поставь",
    ]
    words = raw.split()
    filtered = [w for w in words if w.lower() not in stopwords]
    title = " ".join(filtered).strip()
    return title if len(title) > 1 else ""


def _extract_priority(text: str) -> str:
    text = text.lower()
    if any(w in text for w in ["срочно", "важно", "высокий", "высокая", "критично"]):
        return "high"
    if any(w in text for w in ["низкий", "низкая", "потом", "когда-нибудь"]):
        return "low"
    return "medium"


def _find_task_by_mention(text: str, tasks: list) -> dict | None:
    text_lower = text.lower()
    # Exact substring match first
    for task in tasks:
        if task["title"].lower() in text_lower:
            return task
    # Partial word match
    for task in tasks:
        words = task["title"].lower().split()
        if any(w in text_lower for w in words if len(w) > 3):
            return task
    return None


def _priority_label(priority: str) -> str:
    return {"high": "🔴 высокий", "medium": "🟡 средний", "low": "🟢 низкий"}.get(priority, priority)

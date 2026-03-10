from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import Optional
import storage
import ai_mock

app = FastAPI(title="AI Task Manager")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ── Pages ─────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    tasks = storage.get_tasks()
    pending = [t for t in tasks if t["status"] == "pending"]
    done = [t for t in tasks if t["status"] == "done"]
    high = [t for t in pending if t["priority"] == "high"]
    return templates.TemplateResponse("index.html", {
        "request": request,
        "total": len(tasks),
        "pending": len(pending),
        "done": len(done),
        "high_priority": len(high),
        "recent_tasks": sorted(tasks, key=lambda t: t["created_at"], reverse=True)[:5],
    })


@app.get("/tasks", response_class=HTMLResponse)
async def tasks_page(request: Request, status: str = "all", priority: str = "all"):
    tasks = storage.get_tasks()
    filtered = tasks
    if status != "all":
        filtered = [t for t in filtered if t["status"] == status]
    if priority != "all":
        filtered = [t for t in filtered if t["priority"] == priority]
    filtered = sorted(filtered, key=lambda t: (
        {"high": 0, "medium": 1, "low": 2}.get(t["priority"], 1),
        t["created_at"]
    ))
    return templates.TemplateResponse("tasks.html", {
        "request": request,
        "tasks": filtered,
        "current_status": status,
        "current_priority": priority,
        "total_count": len(tasks),
    })


@app.get("/add", response_class=HTMLResponse)
async def add_page(request: Request):
    return templates.TemplateResponse("add_task.html", {"request": request})


@app.get("/about", response_class=HTMLResponse)
async def about_page(request: Request):
    return templates.TemplateResponse("about.html", {"request": request})


# ── Task API ──────────────────────────────────────────────────────────────────

@app.post("/api/tasks")
async def api_create_task(
    title: str = Form(...),
    description: str = Form(""),
    priority: str = Form("medium"),
    due_date: Optional[str] = Form(None),
    tags: Optional[str] = Form(""),
):
    if not title.strip():
        raise HTTPException(status_code=400, detail="Название задачи обязательно")
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    due = due_date if due_date and due_date.strip() else None
    task = storage.create_task(
        title=title.strip(),
        description=description.strip(),
        priority=priority,
        due_date=due,
        tags=tag_list,
    )
    return RedirectResponse(url="/tasks", status_code=303)


@app.patch("/api/tasks/{task_id}/status")
async def api_toggle_status(task_id: str):
    task = storage.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    new_status = "done" if task["status"] == "pending" else "pending"
    updated = storage.update_task(task_id, status=new_status)
    return updated


@app.delete("/api/tasks/{task_id}")
async def api_delete_task(task_id: str):
    if not storage.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return {"ok": True}


# ── AI API ────────────────────────────────────────────────────────────────────

@app.post("/api/ai/chat")
async def api_ai_chat(request: Request):
    body = await request.json()
    user_input = body.get("message", "").strip()
    if not user_input:
        raise HTTPException(status_code=400, detail="Сообщение не может быть пустым")
    result = ai_mock.process_command(user_input)
    return JSONResponse(result)

from contextlib import asynccontextmanager
from datetime import datetime

import psycopg
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.db import connection, init_schema


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_schema()
    yield


app = FastAPI(title="Docker Delivery Lab", version="0.1.0", lifespan=lifespan)


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=200)


class Task(BaseModel):
    id: int
    title: str
    created_at: datetime
    completed: bool


@app.exception_handler(psycopg.OperationalError)
async def database_unavailable(request: Request, exc: psycopg.OperationalError):
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.get("/")
def root() -> dict[str, str]:
    return {"project": "Docker Delivery Lab", "message": "API is running"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, str]:
    with connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ready"}


@app.post("/tasks", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate) -> Task:
    with connection() as conn:
        row = conn.execute(
            "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title, created_at, completed",
            (task.title,),
        ).fetchone()
    return Task(**row)


@app.get("/tasks", response_model=list[Task])
def list_tasks() -> list[Task]:
    with connection() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at, completed FROM tasks ORDER BY id"
        ).fetchall()
    return [Task(**row) for row in rows]

@app.get("/tasks/{task_id}", response_model=Task)
def get_task(task_id: int) -> Task:
    with connection() as conn:
        row = conn.execute(
            "SELECT id, title, created_at, completed FROM tasks WHERE id = %s",
            (task_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return Task(**row)

@app.patch("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, task: TaskCreate) -> Task:
    with connection() as conn:
        row = conn.execute(
            """
            UPDATE tasks
            SET title = %s
            WHERE id = %s
            RETURNING id, title, created_at, completed
            """,
            (task.title, task_id),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return Task(**row)

@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int) -> Response:
    with connection() as conn:
        row = conn.execute(
            "DELETE FROM tasks WHERE id = %s RETURNING id",
            (task_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return Response(status_code=status.HTTP_204_NO_CONTENT)
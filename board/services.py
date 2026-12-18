from datetime import date

from django.db import transaction

from core.http import APIError
from .models import Task, TaskEvent


TRANSITIONS = {
    "todo": ("in_progress",),
    "in_progress": ("todo", "review"),
    "review": ("in_progress", "done"),
    "done": ("todo",),
}


@transaction.atomic
def create_task(project, actor, data):
    task = project.tasks.create(reporter=actor, **data)
    task.events.create(actor=actor, kind=TaskEvent.Kind.CREATED)
    return task


def history_value(value):
    return value.isoformat() if isinstance(value, date) else value


@transaction.atomic
def update_task(task, actor, data):
    changes = {}
    for field, value in data.items():
        previous = getattr(task, field)
        if previous != value:
            changes[field] = {"old": history_value(previous), "new": history_value(value)}
            setattr(task, field, value)
    if changes:
        task.save(update_fields=[*changes, "updated_at"])
        task.events.create(actor=actor, kind=TaskEvent.Kind.UPDATED, data={"changes": changes})


@transaction.atomic
def change_status(task, actor, status):
    if status not in Task.Status.values:
        raise APIError("invalid_value")
    if status not in TRANSITIONS[task.status]:
        raise APIError("invalid_transition", 409)
    previous = task.status
    task.status = status
    task.save(update_fields=["status", "updated_at"])
    task.events.create(actor=actor, kind=TaskEvent.Kind.STATUS,
                       data={"from": previous, "to": status})


@transaction.atomic
def add_comment(task, actor, content):
    comment = task.comments.create(author=actor, text=content)
    task.events.create(actor=actor, kind=TaskEvent.Kind.COMMENT, data={"comment_id": comment.pk})
    return comment

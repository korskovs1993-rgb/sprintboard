from datetime import date

from core.http import APIError, body, positive_id, text
from .models import Task


def input_fields(request, allowed, required):
    if request.method == "POST":
        return body(request, allowed, {required})
    data = body(request, allowed)
    if not data:
        raise APIError("invalid_fields")
    return data


def project_fields(request):
    allowed = {"name", "description"}
    if request.method == "PATCH":
        allowed.add("archived")
    data = input_fields(request, allowed, "name")
    if "name" in data:
        data["name"] = text(data["name"], 100)
    if "description" in data:
        data["description"] = text(data["description"], 2000, blank=True)
    if "archived" in data and not isinstance(data["archived"], bool):
        raise APIError("invalid_value")
    return data


def parse_date(value):
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise APIError("invalid_value")
    if value != parsed.isoformat():
        raise APIError("invalid_value")
    return parsed


def task_fields(request, project):
    allowed = {"title", "description", "priority", "assignee_id", "due_date"}
    data = input_fields(request, allowed, "title")
    if "title" in data:
        data["title"] = text(data["title"], 200)
    if "description" in data:
        data["description"] = text(data["description"], 10000, blank=True)
    if "priority" in data and data["priority"] not in Task.Priority.values:
        raise APIError("invalid_value")
    if data.get("due_date") is not None:
        data["due_date"] = parse_date(data["due_date"])
    if data.get("assignee_id") is not None:
        user_id = positive_id(data["assignee_id"])
        if not project.memberships.filter(user_id=user_id).exists():
            raise APIError("invalid_assignee")
    return data

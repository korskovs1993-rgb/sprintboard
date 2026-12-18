import re

from django.db.models import Count, Q
from django.utils import timezone

from core.http import APIError, query
from .models import Task


def overdue_condition():
    return Q(due_date__lt=timezone.now().date()) & ~Q(status=Task.Status.DONE)


def filtered_tasks(request, project):
    query(request, {"status", "priority", "assignee_id", "q", "overdue"})
    params = request.GET
    rows = project.tasks.all()
    for field, choices in (("status", Task.Status.values), ("priority", Task.Priority.values)):
        if field in params:
            if params[field] not in choices:
                raise APIError("invalid_query")
            rows = rows.filter(**{field: params[field]})
    if "assignee_id" in params:
        raw = params["assignee_id"]
        if not re.fullmatch("[0-9]{1,9}", raw) or not int(raw):
            raise APIError("invalid_query")
        rows = rows.filter(assignee_id=int(raw))
    if "q" in params:
        term = params["q"].strip()
        if not 1 <= len(term) <= 200:
            raise APIError("invalid_query")
        rows = rows.filter(Q(title__icontains=term) | Q(description__icontains=term))
    if "overdue" in params:
        if params["overdue"] not in ("true", "false"):
            raise APIError("invalid_query")
        condition = overdue_condition()
        rows = rows.filter(condition if params["overdue"] == "true" else ~condition)
    return rows.order_by("-created_at", "-id")


def project_summary(project):
    counts = {status: Count("pk", filter=Q(status=status)) for status in Task.Status.values}
    totals = project.tasks.aggregate(total=Count("pk"), overdue=Count("pk", filter=overdue_condition()),
                                     **counts)
    return {"total": totals.pop("total"), "overdue": totals.pop("overdue"), "by_status": totals}

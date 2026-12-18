from core.http import APIError
from .models import Project, Task


def visible_projects(user):
    return Project.objects.filter(memberships__user=user)


def get_project(user, project_id):
    try:
        return visible_projects(user).get(pk=project_id)
    except Project.DoesNotExist:
        raise APIError("not_found", 404)


def get_task(user, task_id):
    try:
        return Task.objects.select_related("project").get(
            pk=task_id, project__memberships__user=user
        )
    except Task.DoesNotExist:
        raise APIError("not_found", 404)


def require_owner(project, user):
    if project.owner_id != user.pk:
        raise APIError("forbidden", 403)


def require_active(project):
    if project.archived:
        raise APIError("project_archived", 409)

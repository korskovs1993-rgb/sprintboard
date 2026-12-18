from django.contrib.auth.models import User
from django.db import transaction
from django.http import JsonResponse

from core.http import APIError, body, endpoint, no_content, page, query, text
from . import permissions as access
from . import services
from .filters import filtered_tasks, project_summary
from .models import Membership, Project
from .serializers import comment_data, event_data, member_data, project_data, task_data
from .validators import project_fields, task_fields


@endpoint("GET", "POST")
def projects(request):
    if request.method == "GET":
        query(request)
        rows = access.visible_projects(request.user).order_by("-created_at", "-id")
        return page(request, rows, project_data)

    with transaction.atomic():
        project = Project.objects.create(owner=request.user, **project_fields(request))
        Membership.objects.create(project=project, user=request.user)
    return JsonResponse(project_data(project), status=201)


@endpoint("GET", "PATCH")
def project_detail(request, project_id):
    project = access.get_project(request.user, project_id)
    if request.method == "PATCH":
        access.require_owner(project, request.user)
        data = project_fields(request)
        for key, value in data.items():
            setattr(project, key, value)
        project.save(update_fields=data.keys())
    return JsonResponse(project_data(project))


@endpoint("GET", "POST")
def members(request, project_id):
    project = access.get_project(request.user, project_id)
    if request.method == "GET":
        query(request)
        users = User.objects.filter(membership__project=project).order_by("id")
        return page(request, users, lambda user: member_data(user, project))

    access.require_owner(project, request.user)
    access.require_active(project)
    username = text(body(request, {"username"}, {"username"})["username"], 30)
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        raise APIError("user_not_found", 404)
    _, created = Membership.objects.get_or_create(project=project, user=user)
    if not created:
        raise APIError("membership_exists", 409)
    return JsonResponse(member_data(user, project), status=201)


@endpoint("DELETE")
@transaction.atomic
def member_detail(request, project_id, user_id):
    project = access.get_project(request.user, project_id)
    access.require_owner(project, request.user)
    access.require_active(project)
    if user_id == project.owner_id:
        raise APIError("owner_required", 409)
    if project.tasks.filter(assignee_id=user_id).exists():
        raise APIError("member_in_use", 409)
    deleted, _ = project.memberships.filter(user_id=user_id).delete()
    if not deleted:
        raise APIError("not_found", 404)
    return no_content()


@endpoint("GET", "POST")
def tasks(request, project_id):
    project = access.get_project(request.user, project_id)
    if request.method == "GET":
        return page(request, filtered_tasks(request, project), task_data)
    access.require_active(project)
    task = services.create_task(project, request.user, task_fields(request, project))
    return JsonResponse(task_data(task), status=201)


@endpoint("GET")
def summary(request, project_id):
    project = access.get_project(request.user, project_id)
    if request.GET:
        raise APIError("invalid_query")
    return JsonResponse(project_summary(project))


@endpoint("GET", "PATCH", "DELETE")
def task_detail(request, task_id):
    task = access.get_task(request.user, task_id)
    if request.method == "DELETE":
        if task.reporter_id != request.user.pk:
            access.require_owner(task.project, request.user)
        access.require_active(task.project)
        task.delete()
        return no_content()
    if request.method == "PATCH":
        access.require_active(task.project)
        services.update_task(task, request.user, task_fields(request, task.project))
    return JsonResponse(task_data(task))


@endpoint("POST")
def transition(request, task_id):
    task = access.get_task(request.user, task_id)
    access.require_active(task.project)
    data = body(request, {"status"}, {"status"})
    services.change_status(task, request.user, data["status"])
    return JsonResponse(task_data(task))


@endpoint("GET", "POST")
def comments(request, task_id):
    task = access.get_task(request.user, task_id)
    if request.method == "GET":
        query(request)
        return page(request, task.comments.order_by("created_at", "id"), comment_data)
    access.require_active(task.project)
    data = body(request, {"text"}, {"text"})
    comment = services.add_comment(task, request.user, text(data["text"], 2000))
    return JsonResponse(comment_data(comment), status=201)


@endpoint("GET")
def history(request, task_id):
    task = access.get_task(request.user, task_id)
    query(request)
    return page(request, task.events.order_by("created_at", "id"), event_data)

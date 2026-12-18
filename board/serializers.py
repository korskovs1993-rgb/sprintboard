def fields(instance, names):
    return {name: getattr(instance, name) for name in names}


def project_data(project):
    return fields(project, ("id", "name", "description", "owner_id", "archived", "created_at"))


def member_data(user, project):
    return {"id": user.pk, "username": user.username,
            "role": "owner" if user.pk == project.owner_id else "member"}


def task_data(task):
    return fields(task, (
        "id", "project_id", "title", "description", "reporter_id", "assignee_id",
        "priority", "status", "due_date", "created_at", "updated_at",
    ))


def comment_data(comment):
    return fields(comment, ("id", "task_id", "author_id", "text", "created_at"))


def event_data(event):
    return fields(event, ("id", "task_id", "actor_id", "kind", "data", "created_at"))

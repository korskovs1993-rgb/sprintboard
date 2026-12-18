from unittest.mock import patch

from django.db import IntegrityError

from acceptance.base import APICase


class IntegrityTests(APICase):
    def test_event_failure_rolls_back_edit(self):
        task = self.task(self.project())
        events = self.events(task)
        with patch("board.models.TaskEvent.save", side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                self.api("PATCH", self.task_url(task), {"title": "Never saved"})
        self.assertEqual(self.api("GET", self.task_url(task)), task)
        self.assertEqual(self.events(task), events)

    def test_archived_project_does_not_leak_to_staff(self):
        project = self.project()
        task = self.task(project)
        self.api("PATCH", f"/api/projects/{project['id']}/", {"archived": True})
        self.outsider.is_staff = True
        self.outsider.save()
        self.as_user(self.outsider)
        self.api("DELETE", self.task_url(task), status=404, error="not_found")
        self.as_user(self.owner)
        self.assertEqual(self.api("GET", self.task_url(task)), task)

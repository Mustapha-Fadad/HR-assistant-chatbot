"""HTTP contract checks with the model and database boundary replaced at startup."""
import os
import secrets
import sys
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import auth, main


class ApiContract(unittest.TestCase):
    def setUp(self):
        self.user = {"employee_id": 35, "role": "employee"}
        self.chat = {"session_id": "offline", "user": self.user, "message": "Hello"}
        # Don't depend on a developer's local demo settings or signing secret.
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ, AUTH_MODE="off", AUTH_SECRET=secrets.token_hex()))
        stack.enter_context(patch.dict(main.STATE, clear=True))
        self.bot = stack.enter_context(patch.object(main, "Assistant", autospec=True)).return_value
        self.client = stack.enter_context(TestClient(main.app))

    def test_startup_and_ui(self):
        self.bot.warmup.assert_called_once_with()
        health = self.client.get("/health")
        self.assertEqual(health.json(), {"status": "ok", "ready": True, "auth_mode": "off"})
        for path in ("/", "/ui"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn("text/html", response.headers["content-type"])
            self.assertEqual(response.text, main.UI_PAGE.read_text(encoding="utf-8"))

    def test_chat_and_feedback(self):
        self.bot.chat.return_value = {"message_id": "m1", "answer": "Hello", "sources": []}
        response = self.client.post("/chat", json=self.chat)
        self.assertEqual(response.status_code, 200)
        self.bot.chat.assert_called_once_with("offline", self.user, "Hello")
        feedback = dict(session_id="offline", user=self.user, message_id=response.json()["message_id"],
                        rating=-1, correction="Test correction")
        self.bot.feedback.return_value = {"decision": "pending"}
        result = self.client.post("/feedback", json=feedback)
        self.assertEqual(result.json(), {"decision": "pending"})
        self.bot.feedback.assert_called_once_with(**feedback)

    def test_invalid_requests_do_not_reach_assistant(self):
        response = self.client.post("/chat", json=dict(self.chat, message="x" * 4001))
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.post("/feedback", json={"rating": 1}).status_code, 400)
        self.bot.chat.assert_not_called()
        self.bot.feedback.assert_not_called()

    def test_token_identity_and_admin_routes(self):
        os.environ["AUTH_MODE"] = "token"
        employee = {"Authorization": "Bearer " + auth.issue(**self.user)}
        expired = {"Authorization": "Bearer " + auth.issue(**self.user, ttl_s=-10)}
        admin = {"employee_id": 13, "role": "hr_admin"}
        admin_headers = {"Authorization": "Bearer " + auth.issue(**admin)}
        for headers in ({}, expired):
            self.assertEqual(self.client.post("/chat", json=self.chat, headers=headers).status_code, 401)
        mismatched = dict(self.chat, user=admin)
        self.assertEqual(self.client.post("/chat", json=mismatched, headers=employee).status_code, 403)
        self.bot.chat.assert_not_called()
        self.bot.chat.return_value = {"answer": "Hello"}
        self.assertEqual(self.client.post("/chat", json=self.chat, headers=employee).status_code, 200)
        for path in ("/metrics", "/dashboard"):
            self.assertEqual(self.client.get(path).status_code, 401)
            self.assertEqual(self.client.get(path, headers=employee).status_code, 403)
        self.bot.list_learned.return_value = []
        response = self.client.get("/knowledge", params=admin, headers=admin_headers)
        self.assertEqual(response.json(), [])
        self.bot.list_learned.assert_called_once_with(admin)
        review = dict(user=admin, kind="proposal", ref="fixture", action="reject")
        self.bot.review_learned.return_value = {"status": "rejected"}
        response = self.client.post("/knowledge/review", json=review, headers=admin_headers)
        self.assertEqual(response.json(), {"status": "rejected"})
        self.bot.review_learned.assert_called_once_with(admin, "proposal", "fixture", "reject")


if __name__ == "__main__":
    unittest.main()

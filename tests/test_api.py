"""Exercise notebook and agent operations on a disposable NeoCloud deployment."""
import json
import os
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

BASE = os.environ.get("NOTEBOOKS_TEST_API")


@unittest.skipUnless(BASE, "Set NOTEBOOKS_TEST_API to a disposable Notebooks deployment")
class NotebooksTest(unittest.TestCase):
    def call(self, path, method="GET", body=None, status=200):
        encoding = json.dumps(body).encode() if body is not None else None
        request = Request(BASE + path, encoding, {"Content-Type": "application/json"}, method=method)
        try:
            with urlopen(request, timeout=10) as response:
                self.assertEqual(status, response.status)
                return json.load(response) if status != 204 else None
        except HTTPError as error:
            self.assertEqual(status, error.code, error.read().decode())

    def test_link_rename_and_agent_conflict(self):
        name = "Test book " + uuid4().hex[:8]
        book = self.call("notebooks", "POST", {"name": name}, 201)
        ident = book["id"]
        self.addCleanup(self.call, f"notebooks/{ident}", "DELETE", status=204)
        first = self.call("notes", "POST", {"notebook_id": ident, "title": "Release"}, 201)
        body = "# Release\n\nCheck the rollout. #quality"
        first = self.call(f"notes/{first['id']}", "PATCH", {"body": body, "revision": first["revision"]})
        self.call("agent/note", "POST", {"notebook": name, "title": "Review", "body": "See [[Release|plan]]. `[[Release]]`"}, 201)
        review = self.call("agent/note?" + urlencode({"notebook": name, "title": "release"}))
        self.assertEqual(["Review"], review["linkedFrom"])
        self.assertEqual(["quality"], self.call("agent/notes?" + urlencode({"notebook": name, "tag": "#quality"}))["notes"][0]["tags"])
        renamed = self.call(f"notes/{first['id']}/title", "PATCH", {"title": "Rollout", "revision": first["revision"]})
        self.assertTrue(renamed["body"].startswith("# Rollout"))
        target = self.call("agent/note?" + urlencode({"notebook": name, "title": "review"}))
        self.assertEqual("See [[Rollout|plan]]. `[[Release]]`", target["body"])
        appended = self.call("agent/note", "POST", {"notebook": name, "title": "rollout", "body": "Confirmed.", "append": True})
        self.assertFalse(appended["created"])
        self.call(f"notes/{first['id']}", "PATCH", {"body": "Unsaved draft", "revision": renamed["revision"]}, 409)
        self.assertEqual("Rollout", self.call("agent/search?" + urlencode({"notebook": name, "query": "Confirmed"}))["notes"][0]["title"])

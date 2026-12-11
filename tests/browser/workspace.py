"""Local HTTP fixture for the published Notebooks browser assets and workspace API."""

from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import re
from threading import Thread
from urllib.parse import parse_qs, urlsplit


MOUNT = "/apps/notebooks"
STAMP = "2026-12-03T12:00:00.000Z"
LONG_TITLE = "UnbrokenTitle" * 9
LONG_TEXT = "UnbrokenText" * 90
LONG_NOTE = f"{LONG_TEXT}\n\n```text\n{LONG_TEXT}\n```"


class Workspace:
    def __init__(self):
        self.notebooks = {1: "Field Notes", 2: "Personal"}
        self.notes = {
            1: self.note(1, 1, "Launch plan",
                         '# Launch plan\n\nReview [[Milestones|the timeline]] and [[New idea]]. #work\n\n'
                         '- [ ] Check venue\n\n`[[Literal]] #literal`\n\n<script>window.fixtureHtmlRan = true</script>',
                         bookmarked=True),
            2: self.note(2, 1, "Milestones", "Confirm the shipment date. #work\n\n[[Launch plan]]"),
            3: self.note(3, 1, LONG_TITLE, LONG_NOTE),
            4: self.note(4, 2, "Weekend plans", "Visit the museum. #weekend"),
        }
        self.next_note = 5
        self.refuse_load = False
        self.refuse_saves = False
        self.unexpected = []

    @staticmethod
    def note(note_id, notebook_id, title, body, bookmarked=False):
        return dict(id=note_id, notebook_id=notebook_id, title=title, body=body,
                    bookmarked=bookmarked, updated=STAMP, revision=1)

    def create(self, data):
        notebook = data["notebook_id"]
        existing = {note["title"].casefold(): note for note in self.notes.values()
                    if note["notebook_id"] == notebook}
        title = data.get("title", "Untitled").strip()
        if "title" not in data:
            number = 2
            while title.casefold() in existing:
                title = f"Untitled {number}"
                number += 1
        if title.casefold() in existing:
            if data.get("follow"):
                return 200, existing[title.casefold()]
            return 409, {"error": "A note in this notebook already has that title."}
        note = self.note(self.next_note, notebook, title, "")
        self.notes[self.next_note] = note
        self.next_note += 1
        return 201, note

    def rename(self, note, title):
        old_title = note["title"]
        link = re.compile(r"(\[\[)" + re.escape(old_title) + r"(?=[#|\]])", re.IGNORECASE)
        for candidate in self.notes.values():
            if note["notebook_id"] == candidate["notebook_id"]:
                parts = re.split(r"(```[\s\S]*?```|`[^`\n]*`)", candidate["body"])
                body = "".join(part if index % 2 else link.sub(lambda m: m[1] + title, part)
                               for index, part in enumerate(parts))
                if candidate is note and body.startswith(f"# {old_title}\n"):
                    body = f"# {title}" + body[len(old_title) + 2:]
                if body != candidate["body"] or candidate is note:
                    candidate.update(body=body, revision=candidate["revision"] + 1)
        note["title"] = title

    def reply(self, method, url, data):
        path = url.path.removeprefix(f"{MOUNT}/api/")
        if method == "GET" and path == "workspace":
            if self.refuse_load:
                return 503, {"error": "Workspace unavailable."}
            selected = int(parse_qs(url.query).get("notebook", ["0"])[0])
            if selected not in self.notebooks:
                selected = min(self.notebooks)
            notes = [note for note in self.notes.values() if note["notebook_id"] == selected]
            notes.sort(key=lambda n: (n["bookmarked"], n["updated"], n["id"]), reverse=True)
            return 200, dict(notebook=selected, notes=notes, notebooks=[
                dict(id=key, name=name) for key, name in self.notebooks.items()])
        if method == "POST" and path == "notebooks":
            name = data["name"].strip()
            if name.casefold() in {value.casefold() for value in self.notebooks.values()}:
                return 409, {"error": "A notebook already has that name."}
            notebook_id = max(self.notebooks) + 1
            self.notebooks[notebook_id] = name
            return 201, dict(id=notebook_id, name=name)
        notebook_match = re.fullmatch(r"notebooks/(\d+)", path)
        if method == "DELETE" and notebook_match:
            notebook_id = int(notebook_match[1])
            if len(self.notebooks) == 1:
                return 409, {"error": "Keep at least one notebook."}
            del self.notebooks[notebook_id]
            self.notes = {key: note for key, note in self.notes.items()
                          if note["notebook_id"] != notebook_id}
            return 204, None
        if method == "POST" and path == "notes":
            return self.create(data)
        match = re.fullmatch(r"notes/(\d+)(?:/(bookmark|title))?", path)
        if match:
            note_id, action = int(match[1]), match[2]
            note = self.notes.get(note_id)
            if note is None:
                return 404, {"error": "That note no longer exists."}
            if method == "DELETE" and action is None:
                del self.notes[note_id]
                return 204, None
            if method == "PATCH":
                if action == "bookmark":
                    note.update(bookmarked=data["bookmarked"], revision=note["revision"] + 1)
                elif data["revision"] != note["revision"]:
                    return 409, {"error": "This note changed somewhere else."}
                elif action == "title":
                    self.rename(note, data["title"])
                elif self.refuse_saves:
                    return 503, {"error": "Save refused by fixture."}
                else:
                    note.update(body=data["body"], revision=note["revision"] + 1)
                return 200, note
        self.unexpected.append(f"{method} {url.geturl()}")
        return 404, {"error": "Unexpected fixture request."}


@contextmanager
def serve(public_dir, workspace, *, port=0):
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self, path):
            return super().translate_path(path.removeprefix(MOUNT))

        def log_message(self, *_):
            pass

        def dispatch(self):
            url = urlsplit(self.path)
            if self.command == "GET" and not url.path.startswith(f"{MOUNT}/api/"):
                # NeoCloud serves the entry asset at both mount forms without redirecting.
                if url.path == MOUNT:
                    self.path = f"{MOUNT}/index.html"
                if not url.path.startswith(f"{MOUNT}/") and url.path != MOUNT:
                    self.send_error(404)
                    return
                return super().do_GET()
            size = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(size)) if size else {}
            status, value = workspace.reply(self.command, url, payload)
            body = json.dumps(value).encode("utf-8") if status != 204 else b""
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST = do_PATCH = do_DELETE = dispatch

    with ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=public_dir)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}{MOUNT}"
        finally:
            server.shutdown()
            thread.join()

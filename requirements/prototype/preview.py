"""Serve the production browser UI with the browser acceptance API fixture."""

import argparse
from pathlib import Path
import sys
from threading import Event

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "browser"))
from workspace import Workspace, serve


def design_workspace():
    workspace = Workspace()
    workspace.notebooks = {1: "Projects", 2: "Journal"}
    launch = """# Launch plan
Ship the notebooks beta by **16 December**. Owner: Sam.

## Tasks
- [x] Draft the announcement
- [ ] Review the [[Glossary|glossary terms]]
- [ ] Book the demo, see [[Meeting notes]]
  - [ ] Pick a date

> Keep the scope small. ==No new features after freeze.==

```
#not-a-tag [[not a link]]
```

Numbers are in [[Pricing]]. Questions to the [[Ideas#Backlog]]. #project #launch
"""
    # Match the Swift reference's titles, timestamps, and visible content.
    rows = [
        (1, "Launch plan", launch, True, "2026-11-30T13:40:00Z"),
        (1, "Home", "Start here. The [[Launch plan]] is the main thread; the weekly [[Meeting notes]] sit beside it.\n\n## Areas\n- [[Reading list]]\n- [[Ideas]] #ideas\n- [[Glossary]]\n\n#hub", True, "2026-11-30T09:12:00Z"),
        (1, "2026-11-30", "- [ ] Reply to Sam\n- [x] Outline [[Launch plan]]\n\n#daily", False, "2026-11-30T08:30:00Z"),
        (1, "Meeting notes", "Tuesday’s sync. Freeze on the 9th; docs by the 12th.\n\n1. Review [[Launch plan]]\n2. Agree owners\n3. Next sync\n\n#meetings #project", False, "2026-11-29T17:05:00Z"),
        (1, "Roadmap", "Q1 and Q2 themes, ordered by the [[Launch plan]]. #project", False, "2026-11-27T15:00:00Z"),
        (1, "Onboarding checklist", "- [ ] Accounts\n- [ ] Read the [[Glossary]] #reference", False, "2026-11-24T09:30:00Z"),
        (1, "Glossary", "**Note**: a page of Markdown.\n**Notebook**: notes that link to each other.\nUsed in the [[Launch plan]].\n\n#reference", False, "2026-09-03T11:00:00Z"),
        (1, "Ideas", "Half-formed thoughts.\n\n## Backlog\n- Graph view with clusters #ideas\n- A daily note template #ideas", False, "2026-10-29T16:30:00Z"),
        (1, "Reading list", "- *Shape Up*, chapter 3\n- [A pattern language](https://example.com/patterns)\n- ~~Old RFC~~, replaced by [[Ideas#Backlog]]\n\n#reading", False, "2026-11-12T10:00:00Z"),
        (1, "Retro Q3", "What went well, what to change. #meetings", False, "2026-10-02T14:00:00Z"),
        (1, "Formatting sampler", "A paragraph with *italic*, **bold**, ~~strikethrough~~, `inline code` and a [web link](https://example.com).\nA second line in the same paragraph.\n\n1. First\n   1. Nested first\n   2. Nested second\n2. Second\n\n---\n\n<b>Raw HTML</b> stays text. #reference", False, "2026-11-22T12:00:00Z"),
        (1, "Customer calls", "Notes from calls with early users; themes go to [[Ideas]]. #research", False, "2026-11-20T10:15:00Z"),
        (2, "2026-11-29", "A slow Sunday. Planned the week. #daily", False, "2026-11-29T12:00:00Z"),
    ]
    workspace.notes = {
        i: dict(workspace.note(i, notebook, title, text if text.startswith("# ") else f"# {title}\n{text}", bookmark), updated=updated)
        for i, (notebook, title, text, bookmark, updated) in enumerate(rows, 1)
    }
    workspace.next_note = len(rows) + 1
    return workspace


def studio_workspace():
    """The four-note Studio fixture shown in the approved device captures."""
    workspace = Workspace()
    workspace.notebooks = {1: "Studio"}
    rows = [
        ("Launch brief", """A checklist for the small, quiet release. Keep the path from the first run to the release notes clear.

## Before we publish

- [x] Run the release checklist
- [ ] Review the first-run copy

[[Navigation map]] #launch
""", True, "2026-12-03T10:24:00Z"),
        ("3 Dec 2026", "Decisions from the morning check-in.\n\nConfirm owners in the [[Launch brief]]. #launch", False, "2026-12-03T09:16:00Z"),
        ("Interview notes", "People need a faster route to the next decision.\n\nCarry the onboarding findings forward in the [[Launch brief]]. #research", False, "2026-12-02T16:00:00Z"),
        ("Navigation map", "How the library, notes and detail fit together. #design", False, "2026-12-01T10:00:00Z"),
    ]
    workspace.notes = {
        i: dict(workspace.note(i, 1, title, text, bookmark), updated=updated)
        for i, (title, text, bookmark, updated) in enumerate(rows, 1)
    }
    workspace.next_note = len(rows) + 1
    return workspace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4173)
    parser.add_argument("--fixture", choices=("projects", "studio"), default="projects")
    options = parser.parse_args()
    public = ROOT / "app" / "public"
    if not (public / "index.html").is_file():
        parser.error("run npm run build before opening the design preview")
    workspace = studio_workspace() if options.fixture == "studio" else design_workspace()
    with serve(public, workspace, port=options.port) as url:
        print(f"Notebooks design preview: {url}/?note=1", flush=True)
        try:
            Event().wait()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

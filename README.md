# NeoCloud Notebooks

Notebooks keeps Markdown notes in separate libraries. Readers can follow links, browse tags and backlinks, and tick tasks. The writer autosaves and retains a draft if saving fails or an outside change conflicts.

## Run locally

```sh
npm ci --ignore-scripts
npm run build
neocloud dev app
```

The browser uses Fleet UIKit and Markdown-it with HTML disabled. The release includes the UI, icons, fonts and Markdown renderer for same-origin use without a CDN. Notebooks stores its contents in its own NeoCloud Postgres schema. Its four agent routes are listed in the [agent requirements](requirements/designs/001-agent-notes.md).

Run the integration tests against a disposable app. The test creates and deletes a notebook.

```sh
NOTEBOOKS_TEST_API=http://127.0.0.1:8080/apps/notebooks/api/ python3 -m unittest discover -s tests
```

## Port status

This prerelease covers reading and writing, notebook creation and deletion, wiki links and title changes, tags, search, bookmarks and backlinks. API tests cover link rewrites outside code, agent append and search, and stale-write rejection. The approval evidence records the original browser comparisons. The Fleet migration follows the same reading layouts.

Graph shows each note and groups reciprocal references as one line. Complete assistive-technology and touch verification and the entire failure-recovery matrix remain to be verified.

- [Requirements vault](requirements/index.md)
- [Approval evidence and comparison](requirements/approval/index.md)

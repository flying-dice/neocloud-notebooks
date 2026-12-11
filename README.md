# NeoCloud Notebooks

Notebooks keeps Markdown notes in separate libraries. Readers can follow links, browse tags and backlinks, and tick tasks. The writer autosaves and retains a draft if saving fails or an outside change conflicts.

## Run locally

```sh
npm ci --ignore-scripts
npm run build
neocloud dev app
```

The browser app is in [src/](src/) and builds with Svelte and Vite. Vite bundles the pinned Fleet UI Kit npm dependency and Markdown-it with HTML disabled. Builds generate `app/public` for NeoCloud, including the fonts and icons needed to run without a CDN.

Fleet UI Kit supplies the controls, empty states, list rows, dialogs and responsive workspace. [The app stylesheet](src/style.css) sets Notebooks-specific layout and theme values and styles the Markdown reader, editor and graph.

Run `npm run preview:design` for an interactive design preview with an in-memory sample workspace. It uses the same Svelte views and UI Kit bundle as NeoCloud. For Vite hot reload with an existing NeoCloud node, set `NOTEBOOKS_API_ORIGIN` to the node origin and run `npm run dev`.

Notebooks stores its contents in its own NeoCloud Postgres schema. Its four agent routes are listed in the [agent requirements](requirements/designs/001-agent-notes.md).

Run the integration tests against a disposable app. The test creates and deletes a notebook.

```sh
NOTEBOOKS_TEST_API=http://127.0.0.1:8080/apps/notebooks/api/ python3 -m unittest discover -s tests
```

## Port status

This prerelease covers reading and writing, notebook creation and deletion, wiki links and title changes, tags, search, bookmarks and backlinks. API tests cover link rewrites outside code, agent append and search, and stale-write rejection. The approval evidence records the original browser comparisons. The Fleet migration follows the same reading layouts.

Graph shows each note and groups reciprocal references as one line. Complete assistive-technology and touch verification and the entire failure-recovery matrix remain to be verified.

- [Requirements vault](requirements/index.md)
- [Approval evidence and comparison](requirements/approval/index.md)

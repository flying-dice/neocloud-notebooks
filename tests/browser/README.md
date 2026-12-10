# Notebooks browser acceptance

CI serves the public assets from a release archive with deterministic HTTP implementations of the Notebooks routes. It runs on Chromium and WebKit without remote assets.

- Open the slashless app mount. At 900 pixels wide Library, notes and reader are adjacent. At 700 pixels Library opens from a control over the two panes. At 360 × 420, touch opens a note and goes back to the list. Check light and dark at each width, keyboard activation and absence of horizontal page overflow.
- Follow a wiki link in Read, then a backlink. Search the notebook and filter by tag. Show all graph nodes and one edge per linked pair, then open a note from the graph.
- Create and autosave Markdown, reload and read it. Reject a save and keep the draft in Write when navigation is attempted, then save and reload the recovered text.
- Toggle a Markdown task, bookmark a note, rename it and follow the rewritten link, and confirm its deletion. Create, switch and delete notebooks, and check isolation.
- Open the same local-date note twice and keep a local draft when an agent edits the active note.
- Render literal raw HTML and code, and keep very long text and the editor inside the minimum viewport with zoom available.
- Refuse the initial board request and recover from the visible retry.

Run locally after `npm ci --ignore-scripts` and `npm run build`:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r tests/browser/requirements.txt
python -m playwright install chromium webkit
python tests/browser/check_notebooks.py --browser chromium
python tests/browser/check_notebooks.py --browser webkit
```

Use `--public-dir` to test assets assembled in a separate checkout and
`--browser-executable` to select a local browser installation. Supply test names
to run a subset.

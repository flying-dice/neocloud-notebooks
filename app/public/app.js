const app = new Framework7({ el: '#app', name: 'Notebooks', theme: 'ios', darkMode: 'auto', panel: { visibleBreakpoint: 900 } });
app.views.create('.view-main');
app.searchbar.create({ el: '.searchbar', customSearch: true });
const md = window.markdownit({ html: false, linkify: true, breaks: true });
const $el = selector => document.querySelector(selector);
const searchInput = $el('#search');
const params = new URLSearchParams(location.search);
const state = {
  notebooks: [], notebook: Number(params.get('notebook')) || 0,
  notes: [], note: Number(params.get('note')) || null, showNote: params.has('note'),
  mode: 'Read', filter: '', search: '', error: '', draft: '', conflict: null, savingError: false,
};
const marks = { check: '', loading: 'Saving…', saved: 'Saved', conflict: 'Changed elsewhere' };
let pendingSave;
let saveRequest;
let ready = false;
const fold = string => String(string).trim().toLocaleLowerCase();
const esc = string => String(string ?? '').replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
})[c]);
const icon = name => `<i class="f7-icons" aria-hidden="true">${name}</i>`;
const current = () => state.notes.find(note => note.id === state.note);
const notebook = () => state.notebooks.find(item => item.id === state.notebook);

function tokenizeWiki(state, silent) {
  if (state.src.slice(state.pos, state.pos + 2) !== '[[') return false;
  const close = state.src.indexOf(']]', state.pos + 2);
  if (close < 0 || close >= state.posMax) return false;
  const raw = state.src.slice(state.pos + 2, close);
  const [left, shown] = raw.split('|');
  const target = left.split('#')[0].trim();
  if (!target) return false;
  if (!silent) {
    const token = state.push('wikilink', 'a', 0);
    token.meta = { target, label: shown || left };
  }
  state.pos = close + 2;
  return true;
}

md.inline.ruler.after('backticks', 'wikilink', tokenizeWiki);
md.renderer.rules.wikilink = (tokens, index) => {
  const { label, target } = tokens[index].meta;
  return `<a href="#note" class="link ${state.notes.some(note => fold(note.title) === fold(target)) ? '' : 'missing-link'}"
     data-action="follow" data-title="${esc(target)}">${esc(label)}</a>`;
};
const nativeLink = md.renderer.rules.link_open || ((tokens, index, options, _, renderer) => renderer.renderToken(tokens, index, options));
md.renderer.rules.link_open = (tokens, index, options, environment, renderer) => {
  tokens[index].attrSet('target', '_blank');
  tokens[index].attrSet('rel', 'noopener noreferrer');
  return nativeLink(tokens, index, options, environment, renderer);
};

function metadata(body) {
  const safe = [];
  let fence = '';
  for (const line of body.split('\n')) {
    const marker = line.match(/^\s*(`{3,}|~{3,})/)?.[1];
    if (marker) {
      if (!fence) fence = marker;
      else if (fence[0] === marker[0] && marker.length >= fence.length) fence = '';
      continue;
    }
    if (!fence) safe.push(line.replace(/(`+)(.*?)\1/g, ''));
  }
  const source = safe.join('\n').replace(/https?:\/\/\S+/gi, '');
  const links = Array.from(source.matchAll(/\[\[([^#|\]]+)(?:[#|][^\]]*)?\]\]/g), match => match[1].trim());
  const withoutLinks = source.replace(/\[\[[^\]]*\]\]/g, '');
  const tags = Array.from(withoutLinks.matchAll(/(?:^|[^\p{L}\p{N}#/])#([\p{L}\p{N}_/-]+)/gu), match => fold(match[1]))
    .filter(tag => !/^\d+$/.test(tag));
  return { links: [...new Set(links)], tags: [...new Set(tags)].sort() };
}
function short(body) {
  const lines = body.split('\n').map(line => line.trim()).filter(Boolean);
  return (lines.find(line => !line.startsWith('# ')) || lines[0] || '').replace(/[*_~`]/g, '').slice(0, 160);
}
function timestamp(time) {
  const date = new Date(time);
  const now = new Date();
  if (date.toDateString() === now.toDateString()) return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const previous = new Date(now);
  previous.setDate(now.getDate() - 1);
  if (date.toDateString() === previous.toDateString()) return 'Yesterday';
  return new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }).format(date);
}
function localDate() {
  const now = new Date();
  const parts = [now.getFullYear(), now.getMonth() + 1, now.getDate()];
  return parts.map(part => String(part).padStart(2, '0')).join('-');
}
async function api(path, method = 'GET', data) {
  const response = await fetch(`api/${path}`, {
    method, body: data === undefined ? undefined : JSON.stringify(data),
    headers: data === undefined ? {} : { 'Content-Type': 'application/json' },
  });
  if (response.status === 204) return;
  const result = await response.json();
  if (!response.ok) throw Object.assign(new Error(result.error || 'Notebooks did not answer.'), { status: response.status });
  return result;
}
function error(failure) {
  state.error = failure.message || String(failure);
  renderDetail(true);
}
function toast(message) { app.toast.create({ text: message, closeTimeout: 2300 }).open(); }
function syncRow(note) {
  const index = state.notes.findIndex(old => old.id === note.id);
  if (index === -1) state.notes.push(note);
  else state.notes[index] = note;
}

let refreshing = false;
async function refresh({ quiet = false } = {}) {
  if (refreshing || saveRequest) return;
  refreshing = true;
  try {
    const before = current();
    const result = await api(`workspace?notebook=${state.notebook || ''}`);
    const changed = !ready || JSON.stringify(result) !== JSON.stringify({
      notebook: state.notebook, notebooks: state.notebooks, notes: state.notes,
    });
    ready = true;
    if (!changed) return;
    Object.assign(state, result);
    const latest = current();
    const unsaved = before && state.mode === 'Write' && state.draft !== before.body;
    if (unsaved && (!latest || latest.revision !== before.revision)) {
      state.conflict = latest || 'deleted';
      clearTimeout(pendingSave);
    } else if (latest && before && latest.revision !== before.revision) {
      state.draft = latest.body;
    } else if (!latest && state.note) {
      state.note = null;
      state.showNote = false;
      if (before) toast(`“${before.title}” no longer exists.`);
    }
    if (latest && !before && state.mode === 'Write') state.draft = latest.body;
    if (state.filter.startsWith('#') && !state.notes.some(item => metadata(item.body).tags.includes(state.filter.slice(1)))) state.filter = '';
    render({ preserveEditor: state.mode === 'Write' && (unsaved || !before || latest?.revision === before.revision) });
  } catch (failure) {
    if (!quiet) error(failure);
  } finally {
    refreshing = false;
  }
}

function render({ preserveEditor = false } = {}) {
  renderLibrary();
  renderNotes();
  renderDetail(preserveEditor);
}
function sortedNotes() {
  return [...state.notes].sort((a, b) => Number(b.bookmarked) - Number(a.bookmarked) || b.updated.localeCompare(a.updated));
}
function filtered() {
  const query = fold(state.search);
  let notes = sortedNotes().filter(note => {
    if (state.filter === 'bookmarks') return note.bookmarked;
    if (state.filter.startsWith('#')) return metadata(note.body).tags.includes(state.filter.slice(1));
    return true;
  });
  if (query) {
    notes = notes.filter(note => fold(note.title).includes(query) || fold(note.body).includes(query))
      .sort((a, b) => Number(fold(b.title).includes(query)) - Number(fold(a.title).includes(query)))
      .slice(0, 50);
  }
  return notes;
}

function libraryRow(title, symbol, action, value = '', count = '') {
  return `<li><a href="#library" class="item-link item-content external ${action === 'filter' && value === state.filter ? 'selected' : ''}"
    data-action="${action}" data-value="${esc(value)}" aria-label="${esc(title)}"><span class="item-media library-mark">${icon(symbol)}</span>
    <span class="item-inner"><span class="item-title">${esc(title)}</span><span class="item-after">${count}</span></span>
  </a></li>`;
}

function renderLibrary() {
  const tags = new Map();
  for (const note of state.notes) for (const tag of metadata(note.body).tags) tags.set(tag, (tags.get(tag) || 0) + 1);
  const items = [...tags].sort(([a], [b]) => a.localeCompare(b));
  const bookmarks = state.notes.filter(note => note.bookmarked).length;
  $el('#library').innerHTML = `<div class="list list-strong inset"><ul>
    ${libraryRow(notebook()?.name || 'Choose Notebook', 'book_closed_fill', 'notebook-menu', '', state.notes.length)}
  </ul></div><div class="list list-strong inset"><ul>
    ${libraryRow('All Notes', 'doc_text', 'filter', '', state.notes.length)}
    ${libraryRow('Bookmarked', 'bookmark', 'filter', 'bookmarks', bookmarks)}
    ${libraryRow('Graph', 'point_3_connected_trianglepath_dotted', 'filter', 'graph')}
    ${libraryRow('Today’s Note', 'calendar', 'today')}
  </ul></div>
  ${items.length ? `<div class="block-title">Tags</div><div class="list inset"><ul>
    ${items.map(([tag, count]) => libraryRow(tag, 'number', 'filter', '#' + tag, count)).join('')}
  </ul></div>` : ''}`;
}

function renderNotes() {
  const notes = filtered();
  const title = state.filter === 'bookmarks' ? 'Bookmarked' : state.filter.startsWith('#') ? state.filter : 'All Notes';
  $el('#list-header').innerHTML = `<header class="pane-heading">
    <h1>${esc(title)}</h1><p class="meta">${notes.length} ${notes.length === 1 ? 'note' : 'notes'}</p>
    <div class="heading-actions">
      <button class="button button-tonal" data-action="compose" aria-label="New Note">${icon('square_pencil')}</button>
      <button class="button button-tonal" data-action="goto">Go to Note</button>
    </div></header>`;
  $el('#note-list').innerHTML = notes.length ? `<div class="list media-list inset list-dividers-ios"><ul>
    ${notes.map(note => `<li><a href="#note" data-action="note" data-id="${note.id}" class="item-link item-content note-row external ${note.id === state.note ? 'selected' : ''}">
      <span class="item-media">${icon(/^\d{4}-\d\d-\d\d$/.test(note.title) ? 'calendar' : 'doc_text')}</span>
      <span class="item-inner"><span class="item-title-row">
      <span class="item-title note-name">${esc(note.title)}</span>${note.bookmarked ? '<span class="item-after">★</span>' : ''}</span>
      <span class="item-text excerpt">${esc(short(note.body))}</span>
      <span class="row-meta">${timestamp(note.updated)} ${metadata(note.body).tags.map(tag => esc('#' + tag)).join(' ')}</span>
      </span></a></li>`).join('')}
  </ul></div>` : `<div class="block"><strong>${ready ? 'No Notes' : 'Notebook Didn’t Load'}</strong>
    <p>${state.search ? 'Try another search.' : 'Write a Markdown note to get started.'}</p>
    <button class="button button-fill" data-action="${ready ? 'compose' : 'reload'}">${ready ? 'New Note' : 'Try Again'}</button></div>`;
}

function markStatus(text) {
  const footer = $el('.editor-status');
  if (footer) footer.textContent = text;
}

function readBody(note) {
  const body = note.body.startsWith(`# ${note.title}\n`) ? note.body.slice(note.title.length + 3) : note.body;
  const template = document.createElement('template');
  template.innerHTML = md.render(body);
  const available = [];
  let openFence = '';
  note.body.split('\n').forEach((line, index) => {
    const fence = line.match(/^\s*(`{3,}|~{3,})/)?.[1];
    if (fence) {
      if (!openFence) openFence = fence;
      else if (openFence[0] === fence[0] && fence.length >= openFence.length) openFence = '';
    } else if (!openFence) {
      const match = line.match(/^\s*(?:[-+*]|\d+[.)])\s+\[([ xX])\]\s+/);
      if (match) available.push([index, match[1] !== ' ']);
    }
  });
  for (const item of template.content.querySelectorAll('li')) {
    const slot = item.firstChild?.nodeType === Node.TEXT_NODE ? item.firstChild : item.querySelector('p')?.firstChild;
    if (!slot || slot.nodeType !== Node.TEXT_NODE || !/^\[[ xX]\]\s/.test(slot.textContent) || !available.length) continue;
    const [index, checked] = available.shift();
    slot.textContent = slot.textContent.replace(/^\[[ xX]\]\s+/, '');
    const label = document.createElement('label');
    label.className = 'checkbox markdown-task';
    label.innerHTML = `<input type="checkbox" data-task="${index}" aria-label="Mark task ${checked ? 'incomplete' : 'complete'}" ${checked ? 'checked' : ''}><i class="icon-checkbox"></i>`;
    slot.parentNode.insertBefore(label, slot);
  }
  for (const table of template.content.querySelectorAll('table')) {
    const wrapper = document.createElement('div');
    wrapper.className = 'table-wrap';
    table.replaceWith(wrapper);
    wrapper.append(table);
  }
  return template.innerHTML;
}

function graph() {
  const notes = [...state.notes].sort((a, b) => a.id - b.id);
  if (!notes.length) {
    return '<div class="paper"><h1>Graph</h1><p>A note is a dot and a link is a line. Write and link two notes to get started.</p></div>';
  }
  const width = 1000;
  const height = 650;
  const byTitle = new Map(notes.map(note => [fold(note.title), note]));
  const positions = new Map();
  const graphPoints = notes.map((note, index) => {
    const ring = Math.floor(index / 12);
    const slots = Math.min(12, notes.length - ring * 12);
    const angle = (index % 12) * 2 * Math.PI / slots - Math.PI / 2 + ring * 0.3;
    const distance = notes.length === 1 ? 0 : Math.max(.24, 1 - ring * 0.2);
    const x = width / 2 + 358 * distance * Math.cos(angle);
    const y = height / 2 + 252 * distance * Math.sin(angle);
    positions.set(note.id, { x, y });
    return `<button class="button graph-node ${note.id === state.note ? 'open-node' : ''}" data-action="note" data-id="${note.id}"
      aria-label="Open ${esc(note.title)}" aria-current="${note.id === state.note}" title="${esc(note.title)}"
      style="--node-left:${x/width*100}%;--node-top:${y/height*100}%">
      <span class="graph-dot" aria-hidden="true"></span><span class="graph-label">${esc(note.title)}</span>
    </button>`;
  }).join('');
  const used = new Set();
  const lines = [];
  for (const note of notes) {
    for (const title of metadata(note.body).links) {
      const other = byTitle.get(fold(title));
      if (!other || other.id === note.id) continue;
      const pair = [note.id,other.id].sort((a,b) => a-b).join(':');
      if (used.has(pair)) continue;
      used.add(pair);
      const start = positions.get(note.id), end = positions.get(other.id);
      lines.push(`<line x1="${start.x}" y1="${start.y}" x2="${end.x}" y2="${end.y}" />`);
    }
  }
  return `<div class="paper"><h1>Graph</h1><p class="meta">${notes.length} ${notes.length === 1 ? 'note' : 'notes'} · ${lines.length} ${lines.length === 1 ? 'link' : 'links'}</p>
    <div class="card graph-network" aria-label="Notebook graph">
      <svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true">${lines.join('')}</svg>${graphPoints}
    </div></div>`;
}
function renderDetail(preserve = false) {
  const region = $el('#detail');
  $el('.workspace').classList.toggle('show-note', state.showNote || state.filter === 'graph');
  const note = current();
  const starred = $el('.detail-action[data-action="bookmark"]');
  starred.innerHTML = icon(note?.bookmarked ? 'bookmark_fill' : 'bookmark');
  for (const control of document.querySelectorAll('.detail-action')) control.hidden = !note;
  if (preserve && region.querySelector('textarea')) {
    renderEditorNotice();
    return;
  }
  if (state.filter === 'graph') { region.innerHTML = graph(); return; }
  if (!note && state.conflict !== 'deleted') {
    region.innerHTML = `<div class="paper">${state.error ? `<p role="alert">${esc(state.error)}</p>` : ''}
      <h1>Select a Note</h1><p class="meta">Open a note to read its Markdown, links and backlinks.</p></div>`;
    return;
  }
  const isWrite = state.mode === 'Write' || !note;
  let body;
  if (isWrite) {
    body = `<div class="item-input-wrap"><textarea id="draft" aria-label="Markdown text" placeholder="Start writing" spellcheck="true">${esc(state.draft)}</textarea></div>
      <div class="editor-status meta" aria-live="polite">${state.savingError ? 'Couldn’t save' : ''}</div>`;
  } else {
    const details = metadata(note.body);
    const linked = state.notes.filter(candidate => candidate.id !== note.id
      && metadata(candidate.body).links.some(title => fold(title) === fold(note.title)));
    const buttons = notes => notes.map(title => `<li><a class="item-link item-content" href="#note" data-action="follow" data-title="${esc(title)}">
      <div class="item-media">${icon('link')}</div><div class="item-inner"><div class="item-title">${esc(title)}</div></div></a></li>`).join('');
    body = `<p class="meta">${timestamp(note.updated)}</p>
      ${details.tags.map(tag => `<a href="#tag" class="chip external" data-action="filter" data-value="${esc('#' + tag)}"><span class="chip-label">${esc('#' + tag)}</span></a>`).join('')}
      <article class="block note-text">${note.body ? readBody(note) : '<h2>Nothing Written</h2><p>Switch to Write to begin.</p>'}</article>
      ${details.links.length ? `<div class="linked-notes"><h2>Related note</h2><div class="list list-strong inset"><ul>${buttons(details.links)}</ul></div></div>` : ''}
      <div class="linked-notes"><h2>Linked from</h2><div class="list list-strong inset"><ul>${linked.length
        ? linked.map(candidate => `<li><a class="item-link item-content" href="#note" data-action="note" data-id="${candidate.id}">
          <div class="item-media">${icon('arrow_turn_down_right')}</div><div class="item-inner"><div class="item-title">${esc(candidate.title)}
            <div class="item-subtitle">${esc(short(candidate.body))}</div></div></div></a></li>`).join('')
        : '<li class="item-content">Link here from another note with [[Title]].</li>'}</ul></div></div>`;
  }
  region.innerHTML = `<div class="paper">
    <div class="segmented segmented-strong" role="group" aria-label="Note mode">${['Read', 'Write'].map(mode => `<button class="button ${state.mode === mode ? 'button-active' : ''}" data-action="mode" data-value="${mode}" aria-pressed="${state.mode === mode}">${mode}</button>`).join('')}</div>
    <h1>${esc(note?.title || 'Note deleted')}</h1><div id="editor-notice" role="status"></div>${body}</div>`;
  renderEditorNotice();
}
function renderEditorNotice() {
  const notice = $el('#editor-notice');
  if (!notice) return;
  if (state.conflict === 'deleted') {
    notice.innerHTML = '<p>This note was deleted somewhere else. Your draft is still here.</p><button class="button button-fill" data-action="rescue">Save as New Note</button><button class="button" data-action="discard">Discard</button>';
  } else if (state.conflict) {
    notice.innerHTML = '<p>This note changed somewhere else.</p><div class="buttons-row"><button class="button button-fill" data-action="keep">Keep Mine</button><button class="button" data-action="theirs">Use Theirs</button></div>';
  } else {
    notice.textContent = state.error;
  }
}
async function saveDraft() {
  clearTimeout(pendingSave);
  if (saveRequest) await saveRequest;
  const note = current();
  if (state.conflict || !note) return false;
  if (note.body === state.draft) return true;
  const draft = state.draft;
  markStatus(marks.loading);
  saveRequest = api(`notes/${note.id}`, 'PATCH', { body: draft, revision: note.revision })
    .then(result => {
      syncRow(result);
      state.error = '';
      state.savingError = false;
      renderNotes();
      markStatus(marks.saved);
      renderEditorNotice();
      return true;
    })
    .catch(failure => {
      state.error = failure.message;
      state.savingError = true;
      markStatus(failure.status === 409 ? marks.conflict : 'Couldn’t save');
      renderEditorNotice();
      return false;
    });
  const saved = await saveRequest;
  saveRequest = null;
  if (!saved) await refresh({quiet:true});
  return saved;
}
async function canLeave() {
  if (state.conflict) return false;
  if (state.mode === 'Write' && current() && state.draft !== current().body) return saveDraft();
  return !state.savingError;
}
async function openNote(note, mode = 'Read') {
  if (!await canLeave() || !note) return;
  state.note = note.id;
  state.mode = mode;
  state.draft = note.body;
  state.error = '';
  state.showNote = true;
  if (state.filter === 'graph' || !filtered().some(item => item.id === note.id)) {
    state.filter = '';
    state.search = '';
    searchInput.value = '';
  }
  render();
  $el('#detail').scrollTop = 0;
}
async function makeNote(title, follow = false) {
  if (!await canLeave() || !state.notebook) return;
  const prior = title && state.notes.find(note => fold(note.title) === fold(title));
  if (prior && follow) { await openNote(prior); return; }
  const note = await api('notes', 'POST', { notebook_id: state.notebook, title, follow });
  syncRow(note);
  await openNote(note, 'Write');
}
async function switchLibrary(id) {
  if (!await canLeave()) return;
  state.notebook = id;
  state.note = null;
  state.mode = 'Read';
  state.filter = state.search = '';
  searchInput.value = '';
  state.showNote = false;
  app.panel.close('.panel-left');
  await refresh();
}
function notebookMenu() {
  app.actions.create({ buttons: [
    state.notebooks.map(item => ({ text: (state.notebook === item.id ? '✓ ' : '') + esc(item.name), onClick: () => switchLibrary(item.id) })),
    [{ text: 'New Notebook', onClick: () => app.dialog.prompt('Name the notebook', 'New Notebook', async name => {
      try {
        if (!await canLeave()) return;
        const made = await api('notebooks', 'POST', { name });
        await switchLibrary(made.id);
      } catch (failure) { error(failure); }
    }) }, ...(state.notebooks.length > 1 ? [{ text: 'Delete Notebook', color: 'red', onClick: () => app.dialog.confirm('Delete this notebook and all its notes?', async () => {
      try {
        if (!await canLeave()) return;
        await api(`notebooks/${state.notebook}`, 'DELETE');
        await switchLibrary(0);
      } catch (failure) { error(failure); }
    }) }] : [])],
    [{ text: 'Cancel', bold: true }],
  ] }).open();
}
function noteMenu() {
  const note = current();
  if (!note) return;
  app.actions.create({ buttons: [[
    { text: 'Rename', onClick: () => app.dialog.prompt('Enter a note title', 'Rename Note', async title => {
      try {
        if (!await canLeave()) return;
        const updated = current();
        const renamed = await api(`notes/${note.id}/title`, 'PATCH', { title, revision: updated.revision });
        syncRow(renamed); state.draft = renamed.body;
        await refresh();
        render();
      } catch (failure) { error(failure); }
    }, undefined, note.title) },
    { text: 'Delete', color: 'red', onClick: () => app.dialog.confirm('Delete this note?', async () => {
      try {
        if (!await canLeave()) return;
        await api(`notes/${note.id}`, 'DELETE');
        state.note = null; state.showNote = false; state.mode = 'Read';
        await refresh();
      } catch (failure) { error(failure); }
    }) },
  ], [{ text: 'Cancel', bold: true }]] }).open();
}
function gotoNote() {
  let candidates = [];
  const popup = app.popup.create({ content: `<div class="popup"><div class="view"><div class="page"><div class="navbar">
    <div class="navbar-inner"><div class="title">Go to Note</div><div class="right"><button class="link popup-close">Cancel</button></div></div></div>
    <div class="page-content"><div class="list list-strong inset"><ul><li class="item-content item-input"><div class="item-inner">
    <div class="item-input-wrap"><input aria-label="Find or make a note" placeholder="Find or make a note" maxlength="120"></div></div></li></ul></div>
    <div class="list list-strong inset"><ul class="goto-results"></ul></div></div></div></div></div>` });
  const input = popup.el.querySelector('input');
  function results() {
    const query = fold(input.value);
    const score = note => {
      const title = fold(note.title);
      if (!query) return 1;
      if (title === query) return 4;
      if (title.startsWith(query)) return 3;
      if (title.includes(query)) return 2;
      let from = 0;
      for (const char of query) {
        const found = title.indexOf(char, from);
        if (found < 0) return 0;
        from = found + 1;
      }
      return 1;
    };
    candidates = [...state.notes].sort((a, b) => score(b) - score(a) || b.updated.localeCompare(a.updated))
      .filter(note => score(note)).slice(0, 8);
    const create = query && !state.notes.some(note => fold(note.title) === query);
    const list = popup.el.querySelector('.goto-results');
    list.innerHTML = candidates.map(note => `<li><button class="list-button" data-id="${note.id}">${esc(note.title)}</button></li>`).join('')
      + (create ? `<li><button class="list-button" data-id="0">Make “${esc(input.value.trim())}”</button></li>` : '')
      || '<li class="item-content">No notes yet</li>';
    list.onclick = event => {
      const button = event.target.closest('[data-id]');
      if (!button) return;
      const target = Number(button.dataset.id);
      popup.close();
      (target === 0 ? makeNote(input.value.trim()) : openNote(state.notes.find(note => note.id === target))).catch(error);
    };
  }
  input.oninput = results;
  input.onkeydown = event => {
    if (event.key === 'Escape') popup.close();
    if (event.key === 'Enter') popup.el.querySelector('.goto-results button')?.click();
  };
  popup.on('closed', instance => instance.destroy());
  popup.on('opened', () => input.focus());
  results();
  popup.open();
}

document.addEventListener('click', async event => {
  const control = event.target.closest('[data-action]');
  if (!control) return;
  if (control.tagName === 'A') event.preventDefault();
  try {
    const note = current();
    switch (control.dataset.action) {
      case 'notebook-menu': notebookMenu(); break;
      case 'note-menu': noteMenu(); break;
      case 'reload': await refresh(); break;
      case 'compose': await makeNote(); break;
      case 'today': await makeNote(localDate(), true); break;
      case 'goto': gotoNote(); break;
      case 'follow': await makeNote(control.dataset.title, true); break;
      case 'note': await openNote(state.notes.find(item => item.id === Number(control.dataset.id))); break;
      case 'filter':
        if (!await canLeave()) break;
        state.filter = control.dataset.value;
        state.search = ''; searchInput.value = '';
        if (!filtered().some(item => item.id === state.note)) state.note = null;
        if (state.filter !== 'graph' && !state.note) state.showNote = false;
        app.panel.close('.panel-left'); render(); break;
      case 'back':
        if (await canLeave()) { state.showNote = false; if (state.filter === 'graph') state.filter = ''; render(); }
        break;
      case 'mode':
        if (control.dataset.value !== state.mode && await canLeave()) {
          state.mode = control.dataset.value; state.draft = note.body; render();
          if (state.mode === 'Write') $el('#draft')?.focus();
        }
        break;
      case 'bookmark':
        if (note && await canLeave()) {
          const saved = await api(`notes/${note.id}/bookmark`, 'PATCH', { bookmarked: !current().bookmarked });
          syncRow(saved); render();
        }
        break;
      case 'theirs':
        if (current()) { state.draft = current().body; state.conflict = null; state.savingError = false; state.error = ''; render(); }
        break;
      case 'keep':
        state.conflict = null; state.savingError = false; await saveDraft(); renderEditorNotice(); break;
      case 'rescue': {
        const replacement = await api('notes', 'POST', { notebook_id: state.notebook });
        syncRow(replacement); state.note = replacement.id; state.conflict = null; await saveDraft(); render(); break;
      }
      case 'discard':
        state.conflict = null; state.savingError = false; state.draft = ''; state.note = null; state.showNote = false; render(); break;
    }
  } catch (failure) { error(failure); }
});
document.addEventListener('input', event => {
  if (event.target === searchInput) { state.search = searchInput.value; renderNotes(); }
  if (event.target.id === 'draft') {
    state.draft = event.target.value;
    clearTimeout(pendingSave);
    if (!state.conflict) pendingSave = setTimeout(saveDraft, 800);
  }
});
document.addEventListener('change', async event => {
  if (!event.target.matches('[data-task]')) return;
  const note = current();
  const lines = note.body.split('\n');
  const index = Number(event.target.dataset.task);
  lines[index] = lines[index].replace(/\[([xX ])\]/, event.target.checked ? '[x]' : '[ ]');
  try {
    syncRow(await api(`notes/${note.id}`, 'PATCH', { body: lines.join('\n'), revision: note.revision }));
    render();
  } catch (failure) { event.target.checked = !event.target.checked; error(failure); }
});
document.addEventListener('keydown', event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'o') { event.preventDefault(); gotoNote(); }
});
window.addEventListener('beforeunload', event => {
  if (state.conflict || (current() && state.mode === 'Write' && state.draft !== current().body)) event.preventDefault();
});
window.addEventListener('online', () => refresh());
setInterval(() => { if (!document.hidden) refresh({ quiet: true }); }, 4500);
refresh();

<script>
  import EmptyState from './EmptyState.svelte';
  import { metadata, notebook, searchExcerpt, state, timestamp } from './workspace.svelte.js';
  let { notes, title } = $props();

  const query = $derived(state.search.trim());
  const notebookName = $derived(notebook()?.name ?? 'Notebook');
  const searchShown = $derived(state.ready && state.notes.length && (state.compact || state.searchVisible || query));
  // A dated note (Today’s Note, or a title such as “3 Dec 2026”) shows a calendar (story 001).
  const dated = title => /^(\d{4}-\d\d-\d\d|\d{1,2} \p{L}{3,9} \d{4})$/u.test(title);
  // The card's pale tiles take the note's first tag's tone and glyph (#launch the accent and a filled card, #research
  // blue and a quote, #design purple and layered squares); an untagged note takes the accent's.
  const tiles = [['green', 'text.page.fill'], ['orange', 'richtext.page.fill'], ['tint', 'note.card'],
    ['blue', 'note.quote'], ['purple', 'square.3.layers.3d.top.filled']];
  const tile = tag => tag ? tiles[Array.from(tag).reduce((sum, char) => (sum * 31 + char.codePointAt(0)) % 10007, 0) % tiles.length] : tiles[2];
</script>

<section class="ui-workspace-list ui-workspace-list--plain ui-workspace-pane" aria-labelledby="list-title" data-testid="notes-pane" inert={state.libraryOpen}>
  <ui-navigation-bar class="notes-toolbar" appearance="transparent" title-layout="between-items">
    <ui-button slot="leading" class="ui-workspace-toggle ui-workspace-overlay-toggle" configuration="plain" image="sidebar.left"
      data-action="sidebar" aria-label="Library" aria-controls="library" aria-expanded={state.libraryOpen}
      data-testid="sidebar-toggle"></ui-button>
    <ui-button slot="leading" class="ui-workspace-toggle ui-workspace-compact-toggle" configuration="plain" image="chevron.backward"
      title="Notebooks" content-insets="0,8,0,8" data-action="sidebar" aria-label="Library" aria-controls="library"
      aria-expanded={state.libraryOpen} data-testid="sidebar-toggle-compact"></ui-button>
    <h2 slot="title-view" id="list-title" tabindex="-1" data-testid="notes-list-title">{title}</h2>
    {#if state.ready}
      <ui-button slot="trailing" configuration="plain" image="square.and.pencil"
        data-action="compose" aria-label="New Note" data-testid="new-note"></ui-button>
      {#if !state.wide}
        <!-- From 900 up the iPad card's list bar has only New Note: these actions are in the Notebooks pane's More. -->
        <ui-button slot="trailing" configuration="plain" image="ellipsis.circle"
          data-action="list-menu" aria-label="Notes actions" aria-haspopup="dialog" data-testid="list-actions"></ui-button>
      {/if}
    {/if}
  </ui-navigation-bar>
  <!-- On the iPad card the count sits under the list's title and there is no search field: from 700 up search opens
       from Find a note. -->
  {#if searchShown || notes.length}
    <div class="ui-list-header" class:ui-workspace-pane-header={notes.length > 0}>
      {#if searchShown}
        <ui-search-text-field id="search" placeholder="Search" maxlength="200" appearance="grouped"
          accessibility-label="Find a note" text={state.search}
          oneditingChanged={event => { state.search = event.detail.text; }}></ui-search-text-field>
      {/if}
      {#if notes.length}
        <p class="ui-list-header-summary">{notes.length} {notes.length === 1 ? 'note' : 'notes'}{query ? ' in “' + notebookName + '”' : ''}</p>
      {/if}
    </div>
  {/if}
  <div id="note-list" class="ui-workspace-scroll notes">
    {#if notes.length}
      <ul class="ui-list ui-list--plain">
        {#each notes as note (note.id)}
          {@const tags = metadata(note.body).tags}
          {@const excerpt = searchExcerpt(note, query)}
          {@const selected = !state.compact && note.id === state.note}
          {@const [tone, glyph] = tile(tags[0])}
          <li>
            <a href="#note" class="ui-list-row ui-list-row--media" aria-current={selected}
              data-testid="note-row" data-action="note" data-id={note.id}>
              <ui-icon-tile image={dated(note.title) ? 'note.daily' : glyph} data-tone={tone}></ui-icon-tile>
              <span class="ui-list-content">
                <span class="ui-list-headline">
                  <span class="ui-list-title">{note.title}</span>
                  {#if note.bookmarked}
                    <ui-image-view class="bookmark-mark" image="bookmark.fill" point-size="13" aria-label="Bookmarked"></ui-image-view>
                  {/if}
                </span>
                {#if excerpt}<span class="ui-list-subtitle ui-list-secondary">{excerpt}</span>{/if}
                <span class="ui-list-footnote ui-list-secondary"><span>{[timestamp(note.updated), ...tags.map(tag => '#' + tag)].join('  ·  ')}</span></span>
              </span>
              <ui-image-view class="ui-list-accessory ui-list-chevron ui-workspace-compact-accessory" image="chevron.forward" point-size="12"
                tint-color="currentColor" aria-hidden="true"></ui-image-view>
            </a>
          </li>
        {/each}
      </ul>
    {:else if !state.ready && state.error}
      <EmptyState image="exclamationmark.triangle" title="Notebook Didn’t Load" message={state.error} action="reload" actionLabel="Try Again" />
    {:else if state.ready && query}
      <EmptyState image="magnifyingglass" title="Nothing Found" message={'No note in “' + notebookName + '” has “' + query + '” in it.'} />
    {:else if state.ready && state.notes.length}
      <EmptyState image={state.filter === 'bookmarks' ? 'bookmark' : 'number'} title="No Notes Here"
        message={state.filter === 'bookmarks' ? 'Bookmark a note to keep it at the top.' : 'No note carries this tag.'} />
    {:else if state.ready}
      <EmptyState image="doc.text" title="No Notes" message="A note is Markdown. Link notes with [[double brackets]] and tag them with #tags."
        action="compose" actionLabel="New Note" />
    {/if}
  </div>
</section>

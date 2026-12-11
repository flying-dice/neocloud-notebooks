<script>
  import IconTile from './IconTile.svelte';
  import EmptyState from './EmptyState.svelte';
  import { metadata, notebook, searchExcerpt, state, timestamp } from './workspace.svelte.js';
  let { notes, title } = $props();

  const query = $derived(state.search.trim());
  const notebookName = $derived(notebook()?.name ?? 'Notebook');
</script>

<section class="ui-workspace-list ui-workspace-pane" aria-labelledby="list-title" data-testid="notes-pane" inert={state.libraryOpen}>
  <ui-navigation-bar class="notes-toolbar" appearance="transparent" title-layout="between-items">
    <ui-button slot="leading" class="ui-workspace-toggle ui-workspace-overlay-toggle" configuration="plain" image="sidebar.left"
      data-action="sidebar" aria-label="Library" aria-controls="library" aria-expanded={state.libraryOpen}
      data-testid="sidebar-toggle"></ui-button>
    <ui-button slot="leading" class="ui-workspace-toggle ui-workspace-compact-toggle" configuration="plain" image="chevron.left"
      title="Notebooks" content-insets="0,8,0,8" data-action="sidebar" aria-label="Library" aria-controls="library"
      aria-expanded={state.libraryOpen} data-testid="sidebar-toggle-compact"></ui-button>
    <h2 slot="title-view" id="list-title" tabindex="-1" data-testid="notes-list-title">{title}</h2>
    {#if state.ready}
      <ui-button slot="trailing" configuration="plain" image="square.and.pencil"
        data-action="compose" aria-label="New Note" data-testid="new-note"></ui-button>
      <ui-button slot="trailing" configuration="plain" image="ellipsis.circle"
        data-action="list-menu" aria-label="Notes actions" aria-haspopup="dialog" data-testid="list-actions"></ui-button>
    {/if}
  </ui-navigation-bar>
  {#if state.ready && state.notes.length}
    <ui-search-text-field id="search" class="search-field" class:search-revealed={state.searchVisible || !!query} placeholder="Search" maxlength="200" appearance="grouped" clear-button-mode="always"
      accessibility-label="Find a note" text={state.search}
      oneditingChanged={event => { state.search = event.detail.text; }}></ui-search-text-field>
  {/if}
  <div id="note-list" class="ui-workspace-scroll">
    {#if notes.length}
      <div class="list-summary">{notes.length} {notes.length === 1 ? 'note' : 'notes'}{query ? ' in “' + notebookName + '”' : ''}</div>
      <ul class="ui-list ui-list--grouped ui-list--grouped-media">
        {#each notes as note (note.id)}
          {@const tags = metadata(note.body).tags}
          {@const excerpt = searchExcerpt(note, query)}
          {@const selected = !state.compact && note.id === state.note}
          {@const image = /^\d{4}-\d\d-\d\d$/.test(note.title) ? 'calendar' : 'doc_text'}
          <li>
            <a href="#note" class="ui-list-row ui-list-row--media" aria-current={selected}
              data-testid="note-row" data-action="note" data-id={note.id}>
              <IconTile {image} tag={tags[0]} />
              <span class="ui-list-content">
                <span class="ui-list-headline">
                  <span class="ui-list-title">{note.title}</span>
                  {#if note.bookmarked}
                    <ui-image-view image="star_fill" point-size="13" aria-label="Bookmarked"></ui-image-view>
                  {/if}
                </span>
                {#if excerpt}<span class="ui-list-excerpt ui-list-secondary">{excerpt}</span>{/if}
                <span class="ui-list-caption ui-list-secondary">{[timestamp(note.updated), ...tags.map(tag => '#' + tag)].join(' · ')}</span>
              </span>
              <ui-image-view class="ui-list-accessory compact-chevron ui-workspace-compact-accessory" image="chevron.right" point-size="12" aria-hidden="true"></ui-image-view>
            </a>
          </li>
        {/each}
      </ul>
    {:else if !state.ready && state.error}
      <EmptyState image="warning" title="Notebook Didn’t Load" message={state.error} action="reload" actionLabel="Try Again" />
    {:else if state.ready && query}
      <EmptyState image="magnifyingglass" title="Nothing Found" message={'No note in “' + notebookName + '” has “' + query + '” in it.'} />
    {:else if state.ready && state.notes.length}
      <EmptyState image={state.filter === 'bookmarks' ? 'star' : 'number'} title="No Notes Here"
        message={state.filter === 'bookmarks' ? 'Bookmark a note to keep it at the top.' : 'No note carries this tag.'} />
    {:else if state.ready}
      <EmptyState image="doc_text" title="No Notes" message="A note is Markdown. Link notes with [[double brackets]] and tag them with #tags."
        action="compose" actionLabel="New Note" />
    {/if}
  </div>
</section>

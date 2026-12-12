<script>
  import EmptyState from "./EmptyState.svelte";
  import { backlinkExcerpt, editDraft, graph, metadata, readBody, relatedNotes, setMode, state, timestamp } from './workspace.svelte.js';

  const modes = [{ title: 'Read' }, { title: 'Write' }];
  let { note } = $props();
  let showingGraph = $derived(state.filter === 'graph');
  let writing = $derived(state.mode === 'Write' || !note);
  let selectedIndex = $derived(writing ? 1 : 0);
  let lines = $derived(state.draft ? state.draft.split('\n').length : 0);
  let backlinks = $derived(note && !writing ? state.notes
    .filter(candidate => candidate.id !== note.id)
    .map(candidate => ({ candidate, excerpt: backlinkExcerpt(candidate, note.title) }))
    .filter(item => item.excerpt) : []);
  let related = $derived(note && !writing ? relatedNotes(note).map(candidate => ({ candidate })) : []);
  let tags = $derived(note && !writing ? metadata(note.body).tags : []);

  async function changeMode(event) {
    const control = event.currentTarget;
    const next = event.detail.selectedSegmentIndex === 1 ? 'Write' : 'Read';
    if (!await setMode(next)) control.selectedSegmentIndex = selectedIndex;
  }
</script>

<!-- Each linked note is a card of its own: one island row in the Kit's island type (Subheadline titles, a Footnote
     excerpt), so a one-line Related card and a two-line Linked from card take the card's heights. -->
{#snippet links(items, image, pointSize)}
  <div class="linked-list">
    {#each items as { candidate, excerpt } (candidate.id)}
      <ul class="ui-list ui-list--inset-grouped">
        <li><a class="ui-list-row ui-list-row--card" href="#note" data-action="note" data-id={candidate.id}>
          <span class="ui-list-media"><ui-image-view {image} point-size={pointSize} tint-color="currentColor" aria-hidden="true"></ui-image-view></span>
          <span class="ui-list-content">
            <span class="ui-list-title ui-list-state" data-tone="tint">{candidate.title}</span>
            {#if excerpt}<span class="ui-list-caption ui-list-secondary">{excerpt}</span>{/if}
          </span>
          <ui-image-view class="ui-list-secondary" image="chevron.forward" point-size="12" tint-color="currentColor" aria-hidden="true"></ui-image-view>
        </a></li>
      </ul>
    {/each}
  </div>
{/snippet}

<section class="ui-workspace-detail ui-workspace-detail--plain ui-workspace-pane" aria-label="Note" data-testid="note-pane" inert={state.libraryOpen}>
  <!-- The iPhone card centres Notebooks between Back and its capsule; the iPad card puts Note at the leading edge. -->
  <ui-navigation-bar class="reader-bar ui-workspace-pane-header" appearance="transparent" title-layout={state.compact ? 'centered' : 'between-items'}>
    <ui-button slot="leading" class="ui-toolbar-icon ui-toolbar-icon--glass ui-workspace-detail-back" configuration="plain"
      image="chevron.backward" data-action="back" aria-label={showingGraph ? 'Notebooks' : 'Notes list'} data-testid="note-back"></ui-button>
    {#if showingGraph}
      <h2 slot="title-view" id="detail-title" tabindex="-1">Graph</h2>
    {:else if note}
      <h2 slot="title-view" data-testid="reader-compact-title">{state.compact ? 'Notebooks' : 'Note'}</h2>
      {#if state.compact}
        <!-- The iPhone card: Bookmark and More together in one round glass capsule. -->
        <div slot="trailing" class="ui-toolbar-capsule ui-toolbar-icon--glass reader-actions">
          <ui-button configuration="plain" image={note.bookmarked ? 'bookmark.fill' : 'bookmark'}
            data-action="bookmark" aria-pressed={note.bookmarked} aria-label={note.bookmarked ? 'Remove Bookmark' : 'Bookmark'}
            data-testid="bookmark"></ui-button>
          <ui-button configuration="plain" image="ellipsis"
            data-action="note-menu" aria-label="Note actions" aria-haspopup="dialog" data-testid="note-actions"></ui-button>
        </div>
      {:else}
        <!-- The iPad card's Note bar: More only, with Bookmark in it. -->
        <ui-button slot="trailing" configuration="plain" image="ellipsis.circle"
          data-action="note-menu" aria-label="Note actions" aria-haspopup="dialog" data-testid="note-actions"></ui-button>
      {/if}
    {/if}
  </ui-navigation-bar>
  {#if !showingGraph && (note || state.conflict === 'deleted')}
    <div class="reader-controls">
      {#if state.error || state.conflict}
        <div id="editor-notice" class="ui-callout" data-tone={state.conflict ? 'orange' : 'red'} role="status">
          {#if state.conflict === 'deleted'}
            <p class="ui-callout-title">This note was deleted somewhere else. Your draft is still here.</p>
            <div class="ui-action-bar">
              <button class="ui-action-button ui-action-button--prominent" data-action="rescue">Save as New Note</button>
              <button class="ui-action-button" data-action="discard">Discard</button>
            </div>
          {:else if state.conflict}
            <p class="ui-callout-title">This note changed somewhere else.</p>
            <div class="ui-action-bar">
              <button class="ui-action-button ui-action-button--prominent" data-action="keep">Keep Mine</button>
              <button class="ui-action-button" data-action="theirs">Use Theirs</button>
            </div>
          {:else}
            <p class="ui-callout-title">{state.error}</p>
          {/if}
        </div>
      {/if}
      <ui-segmented-control class="ui-segmented-control--capsule mode" items={modes} selectedSegmentIndex={selectedIndex}
        aria-label="Note mode" data-testid="note-mode" onvalueChanged={changeMode}></ui-segmented-control>
    </div>
  {/if}
  <div id="detail" class="note-detail ui-workspace-scroll" class:writing={writing && (note || state.conflict === 'deleted') && !showingGraph}>
    {#if showingGraph}
      {@html graph()}
    {:else if writing && (note || state.conflict === 'deleted')}
      <h1 class="page-title write-title ui-list-subtitle" tabindex="-1">{note?.title ?? 'Note deleted'}</h1>
      <textarea id="draft" class="ui-editor ui-editor--mono draft" data-testid="draft" aria-label="Markdown text" placeholder="Write in Markdown. [[Another note]] links to it, #tag tags this one."
        spellcheck="true" value={state.draft} oninput={event => editDraft(event.currentTarget.value)}></textarea>
      <footer class="ui-section-footer editor-status">
        <span aria-live="polite">{state.saveStatus}</span>
        <span>{lines} {lines === 1 ? 'line' : 'lines'} · {state.draft.length.toLocaleString()} characters</span>
      </footer>
    {:else if note}
      <div class="page">
        <h1 class="page-title" tabindex="-1">{note.title}</h1>
        <p class="ui-list-secondary changed">{timestamp(note.updated, true)}</p>
        {#if tags.length}
          <div class="ui-action-bar tags">
            {#each tags as tag (tag)}
              <button class="ui-pill" type="button" data-tone="tint" data-action="filter" data-value={'#' + tag}><span>#{tag}</span></button>
            {/each}
          </div>
        {/if}
        <article class="ui-prose note-text">
          {#if note.body}
            {@html readBody(note, tags)}
          {:else}
            <EmptyState image="square.and.pencil" title="Nothing Written" message="Choose Write to start the note." heading="h2" />
          {/if}
        </article>
        {#if related.length}
          <!-- The card's hairline between Related note and Linked from, on every width -->
          <section class="ui-section linked related ui-workspace-pane-header ui-workspace-pane-header--always"
            aria-labelledby="related-notes-title" data-testid="related-notes">
            <h2 class="ui-section-header" id="related-notes-title">{related.length === 1 ? 'Related note' : 'Related notes'}</h2>
            {@render links(related, 'link', 17)}
          </section>
        {/if}
        <section class="ui-section linked">
          <h2 class="ui-section-header">Linked from</h2>
          {#if backlinks.length}
            {@render links(backlinks, 'arrow.turn.down.right', 20)}
          {:else}
            <p class="ui-section-footer">No other note links here yet.</p>
          {/if}
        </section>
      </div>
    {:else if state.notes.length}
      <EmptyState image="doc.text" title="No Note Open" message="Pick a note, or start one with New Note." heading="h2" />
    {/if}
  </div>
</section>

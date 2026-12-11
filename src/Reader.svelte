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

{#snippet links(items, image)}
  <ul class="ui-list">
    {#each items as { candidate, excerpt } (candidate.id)}
      <li><a class="ui-list-row" href="#note" data-action="note" data-id={candidate.id}>
        <span class="ui-list-media"><ui-image-view {image} point-size="17" aria-hidden="true"></ui-image-view></span>
        <span class="ui-list-content">{candidate.title}{#if excerpt}<span class="backlink-excerpt ui-list-secondary">{excerpt}</span>{/if}</span>
        <ui-image-view image="chevron.right" point-size="12" aria-hidden="true"></ui-image-view>
      </a></li>
    {/each}
  </ul>
{/snippet}

<section class="ui-workspace-detail ui-workspace-pane" class:graph-pane={showingGraph} aria-label="Note" data-testid="note-pane" inert={state.libraryOpen}>
  <ui-navigation-bar appearance="transparent">
    <ui-button slot="leading" class="ui-toolbar-icon ui-toolbar-icon--glass ui-workspace-detail-back" configuration="plain"
      image="chevron.left" data-action="back" aria-label={showingGraph ? 'Notebooks' : 'Notes list'} data-testid="note-back"></ui-button>
    {#if showingGraph}
      <h2 slot="title-view" id="detail-title" tabindex="-1">Graph</h2>
    {:else if note}
      <h2 slot="leading" class="reader-tablet-title">Note</h2>
      <h2 slot="title-view" class="reader-compact-title" data-testid="reader-compact-title">Notebooks</h2>
      <ui-button slot="trailing" configuration="plain" image="ellipsis.circle"
        data-action="note-menu" aria-label="Note actions" aria-haspopup="dialog" data-testid="note-actions"></ui-button>
      <ui-button slot="trailing" configuration="plain" image={note.bookmarked ? 'star_fill' : 'star'}
        data-action="bookmark" aria-pressed={note.bookmarked} aria-label={note.bookmarked ? 'Remove Bookmark' : 'Bookmark'}
        data-testid="bookmark"></ui-button>
    {/if}
  </ui-navigation-bar>
  {#if !showingGraph && (note || state.conflict === 'deleted')}
    <div class="reader-controls">
      {#if state.error || state.conflict}
        <div id="editor-notice" role="status">
          {#if state.conflict === 'deleted'}
            <p>This note was deleted somewhere else. Your draft is still here.</p>
            <button class="button button-fill" data-action="rescue">Save as New Note</button>
            <button class="button" data-action="discard">Discard</button>
          {:else if state.conflict}
            <p>This note changed somewhere else.</p>
            <button class="button button-fill" data-action="keep">Keep Mine</button>
            <button class="button" data-action="theirs">Use Theirs</button>
          {:else}
            {state.error}
          {/if}
        </div>
      {/if}
      <ui-segmented-control items={modes} selectedSegmentIndex={selectedIndex}
        aria-label="Note mode" data-testid="note-mode" onvalueChanged={changeMode}></ui-segmented-control>
    </div>
  {/if}
  <div id="detail" class="note-detail ui-workspace-scroll" class:writing={writing && (note || state.conflict === 'deleted') && !showingGraph}>
    {#if showingGraph}
      {@html graph()}
    {:else if writing && (note || state.conflict === 'deleted')}
      <h1 class="write-title" tabindex="-1">{note?.title ?? 'Note deleted'}</h1>
      <textarea id="draft" data-testid="draft" aria-label="Markdown text" placeholder="Write in Markdown. [[Another note]] links to it, #tag tags this one."
        spellcheck="true" value={state.draft} oninput={event => editDraft(event.currentTarget.value)}></textarea>
      <footer class="editor-status">
        <span aria-live="polite">{state.saveStatus}</span>
        <span>{lines} {lines === 1 ? 'line' : 'lines'} · {state.draft.length.toLocaleString()} characters</span>
      </footer>
    {:else if note}
      <div class="paper">
        <h1 tabindex="-1">{note.title}</h1>
        <p class="meta">Changed {timestamp(note.updated).replace(/^Yesterday$/, 'yesterday')}</p>
        {#if tags.length}
          <div class="chips">
            {#each tags as tag (tag)}
              <a href="#tag" class="chip" data-action="filter" data-value={'#' + tag}><span class="chip-label">#{tag}</span></a>
            {/each}
          </div>
        {/if}
        <article class="note-text">
          {#if note.body}
            {@html readBody(note, tags)}
          {:else}
            <EmptyState image="square.and.pencil" title="Nothing Written" message="Choose Write to start the note." heading="h2" />
          {/if}
        </article>
        {#if related.length}
          <section class="linked-notes" aria-labelledby="related-notes-title" data-testid="related-notes">
            <h2 id="related-notes-title">{related.length === 1 ? 'Related note' : 'Related notes'}</h2>
            {@render links(related, 'link')}
          </section>
        {/if}
        <section class="linked-notes">
          <h2>Linked from</h2>
          {#if backlinks.length}
            {@render links(backlinks, 'arrow_turn_down_right')}
          {:else}
            <p class="meta">No other note links here yet.</p>
          {/if}
        </section>
      </div>
    {:else if state.notes.length}
      <EmptyState image="doc_text" title="No Note Open" message="Pick a note, or start one with New Note." heading="h2" />
    {/if}
  </div>
</section>

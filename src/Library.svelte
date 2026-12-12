<script>
  import EmptyState from './EmptyState.svelte';
  import { metadata, notebook, state } from './workspace.svelte.js';

  let active = $derived(notebook());
  let tags = $derived.by(() => {
    const counts = new Map();
    for (const note of state.notes) {
      for (const tag of metadata(note.body).tags) counts.set(tag, (counts.get(tag) ?? 0) + 1);
    }
    return [...counts].sort(([a], [b]) => a.localeCompare(b));
  });
  let bookmarks = $derived(state.notes.filter(note => note.bookmarked).length);
</script>

{#snippet libraryRow(title, image, action, value, count)}
  {@const selected = !state.compact && action === 'filter' && value === state.filter}
  <li>
    <button class="ui-list-row ui-list-row--sidebar" data-action={action} data-value={value}
      aria-current={selected} aria-label={title}>
      <span class="ui-list-media"><ui-image-view {image} point-size="17" tint-color="currentColor" aria-hidden="true"></ui-image-view></span>
      <span class="ui-list-title">{title}</span>
      {#if count !== undefined}<span class="ui-list-secondary">{count}</span>{/if}
      <ui-image-view class="ui-list-chevron ui-workspace-compact-accessory" image="chevron.forward" point-size="12"
        tint-color="currentColor" aria-hidden="true"></ui-image-view>
    </button>
  </li>
{/snippet}

<!-- From 900 up the iPad card: Notebooks in the bar with More; below, the prototype's large title. -->
<aside class="ui-workspace-primary ui-workspace-pane" aria-labelledby="library-title" data-testid="library-pane">
  <ui-navigation-bar appearance="transparent" title-layout="between-items">
    <ui-button slot="leading" class="ui-workspace-primary-back" configuration="plain" image="chevron.backward"
      data-action="sidebar" aria-label="Back to notes" data-testid="library-back"></ui-button>
    {#if state.wide}
      <h2 slot="title-view" id="library-title" tabindex="-1">Notebooks</h2>
      <ui-button slot="trailing" configuration="plain" image="ellipsis.circle"
        data-action="library-menu" aria-label="More" aria-haspopup="dialog" data-testid="library-actions"></ui-button>
    {/if}
  </ui-navigation-bar>
  {#if !state.wide}
    <header class="ui-title-bar">
      <h2 id="library-title" class="ui-title-bar-title" tabindex="-1">Notebooks</h2>
    </header>
  {/if}
  <div id="library" class="ui-workspace-scroll library">
    {#if !state.ready && state.error}
      <div class="ui-workspace-compact-only">
        <EmptyState image="exclamationmark.triangle" title="Notebook Didn’t Load" message={state.error} action="reload" actionLabel="Try Again" />
      </div>
    {:else if state.ready}
      {#if !state.wide}<h3 class="ui-section-header">Notebook</h3>{/if}
      <!-- The Library's head ends in the card's hairline under the notebook -->
      <button class="ui-list-row notebook-picker ui-workspace-pane-header ui-workspace-pane-header--always" type="button" data-action="notebook-menu"
        aria-haspopup="dialog" data-testid="notebook-actions" aria-label={active?.name ?? 'Choose Notebook'}>
        <ui-icon-tile image="book.closed.fill"></ui-icon-tile>
        <span class="ui-list-content">
          <span class="ui-list-title">{active?.name ?? 'Choose Notebook'}</span>
          {#if !state.wide}<span class="ui-list-caption ui-list-secondary">{state.notes.length} {state.notes.length === 1 ? 'note' : 'notes'}</span>{/if}
        </span>
        <ui-image-view class="ui-list-secondary" image="chevron.up.chevron.down" point-size="14" tint-color="currentColor" aria-hidden="true"></ui-image-view>
      </button>
      {#if !state.wide}<h3 class="ui-section-header">Library</h3>{/if}
      <ul class="ui-list">
        {@render libraryRow('All Notes', 'doc.text', 'filter', '', state.notes.length)}
        {#if !state.wide}{@render libraryRow('Today’s Note', 'calendar', 'today')}{/if}
        {@render libraryRow('Bookmarked', 'bookmark', 'filter', 'bookmarks', bookmarks)}
        {@render libraryRow('Graph', 'point.3.connected.trianglepath.dotted', 'filter', 'graph')}
      </ul>
      {#if tags.length}
        <h3 class="ui-section-header" class:ui-section-header--caps={state.wide}>Tags</h3>
        <ul class="ui-list">
          {#each tags as [tag, count] (tag)}
            {@render libraryRow(tag, 'number', 'filter', '#' + tag, count)}
          {/each}
        </ul>
      {/if}
    {/if}
  </div>
</aside>

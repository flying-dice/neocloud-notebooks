<script>
  import EmptyState from './EmptyState.svelte';
  import IconTile from './IconTile.svelte';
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
  <li class:tablet-library-only-action={action === 'today'}>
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

<aside class="ui-workspace-primary ui-workspace-pane" aria-labelledby="library-title" data-testid="library-pane">
  <ui-navigation-bar appearance="transparent">
    <ui-button slot="leading" class="ui-workspace-primary-back" configuration="plain" image="chevron.backward"
      data-action="sidebar" aria-label="Back to notes" data-testid="library-back"></ui-button>
    <h2 slot="leading" class="library-tablet-title">Notebooks</h2>
    <ui-button slot="trailing" class="library-tablet-menu" configuration="plain" image="ellipsis.circle"
      data-action="notebook-menu" aria-label="Notebook actions" aria-haspopup="dialog"></ui-button>
  </ui-navigation-bar>
  <header class="ui-title-bar library-large-title">
    <h2 id="library-title" class="ui-title-bar-title" tabindex="-1">Notebooks</h2>
  </header>
  <div id="library" class="ui-workspace-scroll library">
    {#if !state.ready && state.error}
      <div class="ui-workspace-compact-only">
        <EmptyState image="exclamationmark.triangle" title="Notebook Didn’t Load" message={state.error} action="reload" actionLabel="Try Again" />
      </div>
    {:else if state.ready}
      <h3 class="ui-section-header library-section-heading">Notebook</h3>
      <button class="ui-list-row notebook-picker" type="button" data-action="notebook-menu"
        aria-haspopup="dialog" data-testid="notebook-actions" aria-label={active?.name ?? 'Choose Notebook'}>
        <IconTile image="book.closed.fill" />
        <span class="ui-list-content">
          <span class="ui-list-title">{active?.name ?? 'Choose Notebook'}</span>
          <span class="ui-list-caption ui-list-secondary notebook-count">{state.notes.length} {state.notes.length === 1 ? 'note' : 'notes'}</span>
        </span>
        <ui-image-view class="ui-list-secondary" image="chevron.up.chevron.down" point-size="14" tint-color="currentColor" aria-hidden="true"></ui-image-view>
      </button>
      <h3 class="ui-section-header library-section-heading">Library</h3>
      <ul class="ui-list">
        {@render libraryRow('All Notes', 'doc.text', 'filter', '', state.notes.length)}
        {@render libraryRow('Today’s Note', 'calendar', 'today')}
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

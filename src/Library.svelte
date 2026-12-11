<script>
  import EmptyState from './EmptyState.svelte';
  import IconTile from "./IconTile.svelte";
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

{#snippet libraryRow(title, image, action, value, count, tag)}
  {@const selected = !state.compact && action === 'filter' && value === state.filter}
  <li class:tablet-library-only-action={action === 'today'}>
    <button class="ui-list-row ui-list-row--sidebar" data-action={action} data-value={value}
      aria-current={selected} aria-label={title}>
      {#if tag}<IconTile {image} {tag} />
      {:else}<span class="ui-list-media"><ui-image-view {image} point-size="19" tint-color="currentColor" aria-hidden="true"></ui-image-view></span>{/if}
      <span class="ui-list-title">{title}</span>
      {#if count !== undefined}<span class="ui-list-secondary">{count}</span>{/if}
      <ui-image-view class="compact-chevron ui-workspace-compact-accessory" image="chevron.right" point-size="12" aria-hidden="true"></ui-image-view>
    </button>
  </li>
{/snippet}

<aside class="ui-workspace-primary ui-workspace-pane" aria-labelledby="library-title" data-testid="library-pane">
  <ui-navigation-bar appearance="transparent">
    <ui-button slot="leading" class="ui-workspace-primary-back" configuration="plain" image="chevron.left"
      data-action="sidebar" aria-label="Back to notes" data-testid="library-back"></ui-button>
    <h2 slot="leading" class="library-tablet-title">Notebooks</h2>
    <ui-button slot="trailing" class="library-tablet-menu" configuration="plain" image="ellipsis.circle"
      data-action="notebook-menu" aria-label="Notebook actions" aria-haspopup="dialog"></ui-button>
  </ui-navigation-bar>
  <h2 id="library-title" tabindex="-1">Notebooks</h2>
  <div id="library" class="ui-workspace-scroll">
    {#if !state.ready && state.error}
      <div class="ui-workspace-compact-only">
        <EmptyState image="warning" title="Notebook Didn’t Load" message={state.error} action="reload" actionLabel="Try Again" />
      </div>
    {:else if state.ready}
      <h3 class="library-section-heading">Notebook</h3>
      <button class="ui-list-row ui-list-row--card notebook-picker" type="button" data-action="notebook-menu"
        aria-haspopup="dialog" data-testid="notebook-actions" aria-label={active?.name ?? 'Choose Notebook'}>
        <IconTile image="book_closed_fill" notebook />
        <span class="ui-list-content">
          <span class="ui-list-title">{active?.name ?? 'Choose Notebook'}</span>
          <span class="ui-list-caption ui-list-secondary">{state.notes.length} {state.notes.length === 1 ? 'note' : 'notes'}</span>
        </span>
        <ui-image-view image="chevron.up.chevron.down" point-size="14" tint-color="currentColor" aria-hidden="true"></ui-image-view>
      </button>
      <h3 class="library-section-heading">Library</h3>
      <ul class="ui-list ui-list--spaced">
        {@render libraryRow('All Notes', 'doc_text', 'filter', '', state.notes.length)}
        {@render libraryRow('Today’s Note', 'calendar', 'today')}
        {@render libraryRow('Bookmarked', 'star_fill', 'filter', 'bookmarks', bookmarks)}
        {@render libraryRow('Graph', 'point_3_connected_trianglepath_dotted', 'filter', 'graph')}
      </ul>
      {#if tags.length}
        <h3 class="library-tags-heading">Tags</h3>
        <ul class="ui-list ui-list--spaced">
          {#each tags as [tag, count] (tag)}
            {@render libraryRow(tag, 'number', 'filter', '#' + tag, count, tag)}
          {/each}
        </ul>
      {/if}
    {/if}
  </div>
</aside>

<script>
  import { onMount } from 'svelte';
  import { current, filtered, start, state } from './workspace.svelte.js';
  import Library from './Library.svelte';
  import NoteList from './NoteList.svelte';
  import Reader from './Reader.svelte';

  let notes = $derived(filtered());
  let note = $derived(current());
  let listTitle = $derived(state.filter === 'bookmarks' ? 'Bookmarked' :
    state.filter.startsWith('#') ? state.filter : 'All Notes');
  onMount(start);
</script>

<ui-window draws-system-chrome="false" tint-color="var(--accent)">
  <main class="ui-workspace" class:show-primary={state.libraryOpen} class:show-detail={state.showNote || state.filter === 'graph'}>
    <Library />
    <NoteList {notes} title={state.search.trim() ? 'Search' : listTitle} />
    <Reader {note} {listTitle} />
    <button class="ui-workspace-scrim" type="button" data-action="sidebar" aria-label="Close Library" tabindex="-1"></button>
    <div class="toast" role="status" data-testid="toast">{state.toast}</div>
  </main>
  <dialog class="ui-sheet" id="sheet" aria-labelledby="sheet-title" data-testid="dialog"></dialog>
</ui-window>

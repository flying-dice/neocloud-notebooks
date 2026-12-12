<script>
  let { image, tag } = $props();
  // The card's pale tiles take the note's first tag's tone (#launch the accent, #research blue, #design purple); an
  // untagged note and the notebook take the accent.
  const tones = ['green', 'orange', 'tint', 'blue', 'purple'];
  const tone = $derived(tag ? tones[Array.from(tag).reduce((sum, char) => (sum * 31 + char.codePointAt(0)) % 10007, 0) % tones.length] : 'tint');
</script>

<span class="ui-list-icon-tile ui-list-icon-tile--tinted" data-tone={tone}>
  <ui-image-view {image} point-size="17" tint-color="currentColor" aria-hidden="true"></ui-image-view>
</span>

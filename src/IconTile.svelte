<script>
  let { image, tag, notebook = false } = $props();
  const colors = [
    ['#5856d6', '#5e5ce6', 'white'], ['#af52de', '#bf5af2', 'black'], ['#ff2d55', '#ff375f', 'black'],
    ['#ff9500', '#ff9f0a', 'black'], ['#34c759', '#30d158', 'black'], ['#30b0c7', '#40c8e0', 'black'],
    ['#a2845e', '#ac8e68', 'black'], ['#00c7be', '#63e6e2', 'black'], ['#32ade6', '#64d2ff', 'black'],
    ['#8e8e93', '#8e8e93', 'black'],
  ];
  const color = $derived(colors[notebook ? 7 : tag ?
    Array.from(tag).reduce((sum, char) => (sum * 31 + char.codePointAt(0)) % 10007, 0) % 9 : 9]);
</script>

<span class="ui-list-icon-tile" style:--ui-icon-tile-fill={'light-dark(' + color[0] + ', ' + color[1] + ')'} style:--ui-icon-tile-label={color[2]}>
  <ui-image-view {image} point-size="17" tint-color="currentColor" aria-hidden="true"></ui-image-view>
</span>

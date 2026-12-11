<script>
  let { image, title, message, action, actionLabel, heading = 'h3' } = $props();
</script>

<ui-content-unavailable-view layout="compact" {image} text={title} secondary-text={message}
  heading-level={Number(heading.slice(1))} button-title={actionLabel} button-style="filled"
  data-action={action}></ui-content-unavailable-view>

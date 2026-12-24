<script setup lang="ts">
const {
  variant = 'primary',
  type = 'button',
  busy,
} = defineProps<{
  variant?: 'primary' | 'secondary' | 'quiet' | 'danger'
  type?: 'button' | 'submit'
  busy?: boolean
}>()
</script>

<template>
  <!-- aria-disabled rather than disabled: a disabled button would lose keyboard focus. -->
  <button :type="type" :class="variant" :aria-disabled="busy">
    <slot />
  </button>
</template>

<style scoped>
button {
  min-height: 2.75rem;
  padding: var(--space-2) var(--space-5);
  border: 1px solid transparent;
  border-radius: var(--radius);
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color 0.15s,
    color 0.15s;
}

button[aria-disabled='true'] {
  opacity: 0.65;
  cursor: progress;
}

.primary {
  background: var(--color-accent);
  color: var(--color-on-accent);
}

.primary:hover {
  background: var(--color-accent-strong);
}

.secondary {
  border-color: var(--color-control);
  background: var(--color-surface);
  color: var(--color-ink);
}

.quiet {
  padding-inline: var(--space-3);
  background: none;
  color: var(--color-ink-soft);
}

.secondary:hover,
.quiet:hover {
  background: var(--color-hover);
  color: var(--color-ink);
}

.danger {
  border-color: currentcolor;
  background: var(--color-surface);
  color: var(--color-danger);
}

.danger:hover {
  background: var(--color-danger-surface);
}
</style>

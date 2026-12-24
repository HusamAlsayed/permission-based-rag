<script setup lang="ts">
const { tone } = defineProps<{ tone: 'error' | 'warning' | 'success' }>()
</script>

<template>
  <div class="alert" :class="tone" :role="tone === 'error' ? 'alert' : 'status'">
    <slot />
  </div>
</template>

<style scoped>
.alert {
  display: grid;
  gap: var(--space-2);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius);
  overflow-wrap: anywhere;
}

.error {
  background: var(--color-danger-surface);
  color: var(--color-danger);
}

.warning {
  background: var(--color-warning-surface);
}

.success {
  background: var(--color-success-surface);
}
</style>

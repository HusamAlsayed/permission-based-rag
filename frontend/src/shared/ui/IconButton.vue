<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'

import BaseIcon from './BaseIcon.vue'
import type { IconName } from './icons'

const {
  label,
  to,
  variant = 'quiet',
  type = 'button',
} = defineProps<{
  icon: IconName
  /** What it does, and to what: the tooltip, and the name for screen readers. */
  label: string
  /** Makes it a link. */
  to?: RouteLocationRaw
  variant?: 'primary' | 'quiet' | 'danger'
  type?: 'button' | 'submit'
}>()
</script>

<template>
  <RouterLink
    v-if="to"
    :to="to"
    class="icon-button"
    :class="variant"
    :aria-label="label"
    :title="label"
  >
    <BaseIcon :name="icon" />
  </RouterLink>
  <button
    v-else
    :type="type"
    class="icon-button"
    :class="variant"
    :aria-label="label"
    :title="label"
  >
    <BaseIcon :name="icon" />
  </button>
</template>

<style scoped>
.icon-button {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: 2.75rem;
  height: 2.75rem;
  padding: 0;
  border: 0;
  border-radius: var(--radius);
  background: none;
  color: var(--color-ink-soft);
  cursor: pointer;
  transition:
    background-color 0.15s,
    color 0.15s;
}

.quiet:hover {
  background: var(--color-accent-surface);
  color: var(--color-accent-strong);
}

.danger:hover {
  background: var(--color-danger-surface);
  color: var(--color-danger);
}

.primary {
  background: var(--color-accent);
  color: var(--color-on-accent);
}

.primary:hover {
  background: var(--color-accent-strong);
}
</style>

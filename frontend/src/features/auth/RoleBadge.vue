<script setup lang="ts">
import { roleHue } from './role-color'

const { role } = defineProps<{ role: string }>()
</script>

<template>
  <span class="badge" :style="{ '--hue': roleHue(role) }">{{ role }}</span>
</template>

<style scoped>
.badge {
  padding: 0.1rem 0.6rem;
  border-radius: 99px;
  background: oklch(0.9 0.08 var(--hue));
  color: oklch(0.3 0.1 var(--hue));
  font-size: var(--text-small);
  font-weight: 600;
}
</style>

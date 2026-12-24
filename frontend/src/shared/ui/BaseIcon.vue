<script setup lang="ts">
import { ICONS, type IconName } from './icons'

const { name } = defineProps<{ name: IconName }>()
</script>

<template>
  <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="ICONS[name]" /></svg>
</template>

<style scoped>
svg {
  flex: none;
  width: 1.375rem;
  height: 1.375rem;
  fill: none;
  stroke: currentcolor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}
</style>

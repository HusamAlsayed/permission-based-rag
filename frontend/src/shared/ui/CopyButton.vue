<script setup lang="ts">
import { ref, watch } from 'vue'

import BaseButton from './BaseButton.vue'

const { text, label } = defineProps<{ text: string; label: string }>()

const outcome = ref<'copied' | 'failed' | null>(null)
watch(
  () => text,
  () => (outcome.value = null),
)

async function copy(): Promise<void> {
  try {
    // Rejected without permission, and missing altogether outside HTTPS and localhost.
    await navigator.clipboard.writeText(text)
    outcome.value = 'copied'
  } catch {
    outcome.value = 'failed'
  }
}
</script>

<template>
  <span class="copy">
    <BaseButton variant="secondary" @click="copy">{{ label }}</BaseButton>
    <span role="status">
      <template v-if="outcome === 'copied'">Copied</template>
      <template v-else-if="outcome === 'failed'">
        Couldn't copy. Select the text and copy it.
      </template>
    </span>
  </span>
</template>

<style scoped>
.copy {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
}

[role='status'] {
  color: var(--color-ink-soft);
  font-size: var(--text-small);
}
</style>

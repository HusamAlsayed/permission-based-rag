<script setup lang="ts">
import { computed } from 'vue'

import { renderMarkdown } from './markdown'

const { text } = defineProps<{ text: string }>()
const html = computed(() => renderMarkdown(text))
</script>

<template>
  <!-- eslint-disable-next-line vue/no-v-html -- renderMarkdown only returns safe HTML -->
  <div class="answer-text" v-html="html" />
</template>

<style scoped>
.answer-text {
  max-width: var(--measure);
  overflow-wrap: anywhere;
}

.answer-text :deep(> * + *) {
  margin-top: var(--space-4);
}

.answer-text :deep(:is(h1, h2, h3, h4)) {
  margin-top: var(--space-5);
  font-size: var(--text-lead);
  font-weight: 650;
  letter-spacing: 0;
}

.answer-text :deep(:is(ul, ol)) {
  padding-left: var(--space-5);
}

.answer-text :deep(li + li) {
  margin-top: var(--space-1);
}

.answer-text :deep(:is(pre, table)) {
  display: block;
  overflow-x: auto;
}

.answer-text :deep(pre) {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius);
  background: var(--color-hover);
}

.answer-text :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.9em;
}

.answer-text :deep(:is(th, td)) {
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--color-line);
  text-align: left;
}
</style>

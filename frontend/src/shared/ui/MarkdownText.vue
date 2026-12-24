<script setup lang="ts">
import { computed } from 'vue'

import { renderMarkdown } from '@/shared/markdown'

const { text, keepLineBreaks } = defineProps<{
  text: string
  /** For text that may not be Markdown, where a line break means one. */
  keepLineBreaks?: boolean
}>()
const html = computed(() => renderMarkdown(text, { keepLineBreaks }))
</script>

<template>
  <!-- eslint-disable-next-line vue/no-v-html -- renderMarkdown only returns safe HTML -->
  <div class="markdown" v-html="html" />
</template>

<style scoped>
.markdown {
  max-width: var(--measure);
  overflow-wrap: anywhere;
}

.markdown :deep(> * + *) {
  margin-top: var(--space-4);
}

.markdown :deep(:is(h1, h2, h3, h4)) {
  margin-top: var(--space-5);
  font-size: var(--text-lead);
  font-weight: 650;
  letter-spacing: 0;
}

.markdown :deep(:is(ul, ol)) {
  padding-left: var(--space-5);
}

.markdown :deep(li + li) {
  margin-top: var(--space-1);
}

.markdown :deep(:is(pre, table)) {
  display: block;
  overflow-x: auto;
}

.markdown :deep(pre) {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius);
  background: var(--color-hover);
}

.markdown :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.9em;
}

.markdown :deep(:is(th, td)) {
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--color-line);
  text-align: left;
}
</style>

<script setup lang="ts">
import { computed } from 'vue'

import type { Citation } from '@/api/client'

import { groupBySource } from './citations'

const { citations } = defineProps<{ citations: readonly Citation[] }>()
const sources = computed(() => groupBySource(citations))
</script>

<template>
  <section aria-labelledby="sources-heading">
    <h2 id="sources-heading">Quoted sources</h2>
    <p v-if="sources.length === 0" class="none">This answer quotes no documents.</p>
    <ol v-else>
      <li v-for="source in sources" :key="source.docId">
        <h3>{{ source.title }}</h3>
        <p class="doc-id">{{ source.docId }}</p>
        <blockquote v-for="quote in source.quotes" :key="quote">
          <mark>{{ quote }}</mark>
        </blockquote>
      </li>
    </ol>
  </section>
</template>

<style scoped>
ol {
  list-style: none;
}

li {
  padding-block: var(--space-4);
  border-bottom: 1px solid var(--color-line);
}

li:last-child {
  border-bottom: 0;
}

h3 {
  font-size: var(--text-body);
  font-weight: 650;
}

.doc-id,
.none {
  color: var(--color-ink-soft);
}

blockquote {
  margin-top: var(--space-3);
  font-size: var(--text-small);
  line-height: 1.7;
  overflow-wrap: anywhere;
}

mark {
  padding: 0.15em 0.3em;
  background: linear-gradient(var(--color-marker) 0 0) no-repeat;
  color: var(--color-on-marker);
  box-decoration-break: clone;
  animation: highlight 0.8s ease-out;
}

@keyframes highlight {
  from {
    background-size: 0 100%;
    color: inherit;
  }
}
</style>

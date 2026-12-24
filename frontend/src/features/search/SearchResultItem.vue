<script setup lang="ts">
import type { SearchResult } from '@/api/client'
import IconButton from '@/shared/ui/IconButton.vue'

const { result, canEdit } = defineProps<{ result: SearchResult; canEdit: boolean }>()
</script>

<template>
  <article class="card">
    <header>
      <h2>
        <RouterLink :to="{ name: 'document', params: { docId: result.doc_id } }">
          {{ result.title }}
        </RouterLink>
      </h2>
      <div class="aside">
        <p class="score">Match {{ result.score.toFixed(2) }}</p>
        <IconButton
          v-if="canEdit"
          icon="edit"
          :label="`Edit ${result.title}`"
          :to="{ name: 'document-edit', params: { docId: result.doc_id } }"
        />
      </div>
    </header>
    <p class="text">{{ result.text }}</p>
    <footer>
      <span class="doc-id">{{ result.doc_id }}</span>
      <span>Passage {{ result.chunk_index + 1 }}</span>
      <span>{{ result.category }}</span>
      <span v-if="result.tags.length > 0">Tags: {{ result.tags.join(', ') }}</span>
    </footer>
  </article>
</template>

<style scoped>
article {
  display: grid;
  gap: var(--space-3);
}

header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
}

h2 {
  min-width: 0;
  font-size: var(--text-lead);
  overflow-wrap: anywhere;
}

.aside {
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--space-2);
}

.score {
  padding: 0.1rem 0.6rem;
  border-radius: 99px;
  background: var(--color-accent-surface);
  color: var(--color-accent-strong);
  font-size: var(--text-small);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

footer {
  color: var(--color-ink-soft);
  font-size: var(--text-small);
}

.text {
  max-width: var(--measure);
  white-space: pre-line;
  overflow-wrap: anywhere;
}

footer {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-4);
}
</style>

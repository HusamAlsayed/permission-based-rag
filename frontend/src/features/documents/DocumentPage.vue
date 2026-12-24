<script setup lang="ts">
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { useApi } from '@/api/client'
import { describeError } from '@/api/errors'
import { canChangeDocument } from '@/features/auth/permissions'
import RoleBadge from '@/features/auth/RoleBadge.vue'
import { useSessionStore } from '@/features/auth/session'
import { formatDate } from '@/shared/format-date'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import KebabMenu from '@/shared/ui/KebabMenu.vue'
import MarkdownText from '@/shared/ui/MarkdownText.vue'

import DeleteDocument from './DeleteDocument.vue'
import { documentKey, invalidateDocuments } from './documents-cache'
import { useWriters } from './use-writers'

const { docId } = defineProps<{ docId: string }>()

const api = useApi()
const session = useSessionStore()
const queryClient = useQueryClient()
const { writerName } = useWriters()
const deletedId = ref<string | null>(null)

const { data, error, isFetching, refetch } = useQuery({
  queryKey: computed(() => documentKey(docId)),
  queryFn: ({ queryKey: [, id], signal }) => api.getDocument(id, signal),
  gcTime: 0,
})
const info = computed(() => data.value?.document)
const canChange = computed(
  () => info.value !== undefined && canChangeDocument(session.roles, info.value.allowed_roles),
)

function onDeleted(): void {
  deletedId.value = docId
  void invalidateDocuments(queryClient)
}
</script>

<template>
  <p class="back"><RouterLink :to="{ name: 'documents' }">All documents</RouterLink></p>

  <BaseAlert v-if="deletedId === docId" tone="success">
    The document is deleted. Searches and answers no longer use it.
  </BaseAlert>
  <BaseAlert v-else-if="error && !isFetching" tone="error">
    <p>{{ describeError(error) }}</p>
    <p><BaseButton variant="secondary" @click="refetch()">Try again</BaseButton></p>
  </BaseAlert>
  <article v-else-if="data && info">
    <header>
      <h1>{{ info.title }}</h1>
      <DeleteDocument
        v-if="canChange"
        v-slot="{ open }"
        :doc-id="docId"
        :title="info.title"
        @deleted="onDeleted"
      >
        <!-- Delete is the only action that is not a link. -->
        <KebabMenu
          :label="`Actions for ${info.title}`"
          :items="[
            {
              key: 'edit',
              label: 'Edit',
              icon: 'edit',
              to: { name: 'document-edit', params: { docId } },
            },
            { key: 'delete', label: 'Delete', icon: 'delete', isDanger: true },
          ]"
          @select="open"
        />
      </DeleteDocument>
    </header>
    <dl>
      <div>
        <dt>Shared with</dt>
        <dd class="roles">
          <RoleBadge v-for="role in info.allowed_roles" :key="role" :role="role" />
        </dd>
      </div>
      <div>
        <dt>Category</dt>
        <dd>{{ info.category }}</dd>
      </div>
      <div v-if="info.tags.length > 0">
        <dt>Tags</dt>
        <dd>{{ info.tags.join(', ') }}</dd>
      </div>
      <div>
        <dt>Updated</dt>
        <dd>
          <time :datetime="info.updated_at">{{ formatDate(info.updated_at) }}</time>
        </dd>
      </div>
      <div>
        <dt>Writer</dt>
        <dd>{{ info.writer === null ? 'Unknown' : writerName(info.writer) }}</dd>
      </div>
      <div>
        <dt>Document ID</dt>
        <dd class="doc-id">{{ info.doc_id }}</dd>
      </div>
    </dl>
    <BaseAlert v-if="data.content === null" tone="warning">
      The text of this document was not kept when it was added, so it can't be shown here. Searches
      and answers still use it.
    </BaseAlert>
    <div v-else class="card"><MarkdownText :text="data.content" keep-line-breaks /></div>
  </article>
  <p v-else role="status">Loading…</p>
</template>

<style scoped>
.back {
  margin-bottom: var(--space-4);
}

article {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-5);
}

header {
  display: flex;
  align-items: start;
  justify-content: space-between;
  gap: var(--space-4);
}

h1 {
  min-width: 0;
  overflow-wrap: anywhere;
}

.roles {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
}

dl {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3) var(--space-6);
}

dt {
  color: var(--color-ink-soft);
  font-size: var(--text-small);
}
</style>

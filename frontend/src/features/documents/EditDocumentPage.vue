<script setup lang="ts">
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { useApi } from '@/api/client'
import { describeError } from '@/api/errors'
import { canChangeDocument } from '@/features/auth/permissions'
import { useSessionStore } from '@/features/auth/session'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'

import DeleteDocument from './DeleteDocument.vue'
import { documentKey, invalidateDocuments } from './documents-cache'
import EditDocumentForm from './EditDocumentForm.vue'

const { docId } = defineProps<{ docId: string }>()

const api = useApi()
const session = useSessionStore()
const queryClient = useQueryClient()
const deletedId = ref<string | null>(null)

// Never start editing from a cached copy: saving it would undo changes made since. `gcTime`
// drops it on a timer, which can be late when the page is reopened at once.
queryClient.removeQueries({ queryKey: documentKey(docId) })
const { data, error, isFetching, refetch } = useQuery({
  queryKey: computed(() => documentKey(docId)),
  queryFn: ({ queryKey: [, id], signal }) => api.getDocument(id, signal),
  gcTime: 0,
  // A newer version could replace the form, and with it what the user typed.
  refetchOnReconnect: false,
})

function onDeleted(): void {
  deletedId.value = docId
  void invalidateDocuments(queryClient)
}
</script>

<template>
  <h1>Edit or delete a document</h1>
  <p class="lead">
    Document <span class="doc-id">{{ docId }}</span>
  </p>

  <div class="page-body sections">
    <BaseAlert v-if="deletedId === docId" tone="success">
      <p>The document is deleted. Searches and answers no longer use it.</p>
      <p><RouterLink :to="{ name: 'documents' }">Back to the documents</RouterLink></p>
    </BaseAlert>
    <BaseAlert
      v-else-if="data && !canChangeDocument(session.roles, data.document.allowed_roles)"
      tone="warning"
    >
      You can read this document, but none of your roles may change it.
    </BaseAlert>
    <template v-else-if="data">
      <EditDocumentForm :stored="data" />
      <DeleteDocument :doc-id="docId" @deleted="onDeleted" />
    </template>
    <BaseAlert v-else-if="error && !isFetching" tone="error">
      <p>{{ describeError(error) }}</p>
      <p><BaseButton variant="secondary" @click="refetch()">Try again</BaseButton></p>
    </BaseAlert>
    <p v-else role="status">Loading…</p>
  </div>
</template>

<style scoped>
.sections {
  display: grid;
  gap: var(--space-5);
}
</style>

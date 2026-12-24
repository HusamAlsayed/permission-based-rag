<script setup lang="ts">
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { useApi } from '@/api/client'
import { describeError } from '@/api/errors'
import { canChangeDocument } from '@/features/auth/permissions'
import { useSessionStore } from '@/features/auth/session'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'

import { documentKey } from './documents-cache'
import EditDocumentForm from './EditDocumentForm.vue'

const { docId } = defineProps<{ docId: string }>()

const api = useApi()
const session = useSessionStore()
const queryClient = useQueryClient()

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
</script>

<template>
  <h1>Edit a document</h1>
  <p class="lead">
    Document
    <RouterLink class="doc-id" :to="{ name: 'document', params: { docId } }">{{
      docId
    }}</RouterLink>
  </p>

  <div class="page-body sections">
    <BaseAlert
      v-if="data && !canChangeDocument(session.roles, data.document.allowed_roles)"
      tone="warning"
    >
      You can read this document, but none of your roles may change it.
    </BaseAlert>
    <EditDocumentForm v-else-if="data" :stored="data" />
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

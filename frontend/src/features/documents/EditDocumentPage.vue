<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { useApi } from '@/api/client'
import { findSearchedDocument, invalidateSearches } from '@/features/search/search-cache'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'

import { documentSchema, emptyDocument } from './document-form'
import DeleteDocument from './DeleteDocument.vue'
import DocumentFields from './DocumentFields.vue'

const { docId } = defineProps<{ docId: string }>()

const api = useApi()
const queryClient = useQueryClient()
const outcome = ref<'replaced' | 'deleted' | null>(null)
const known = findSearchedDocument(queryClient, docId)

const { values, errors, formError, isSubmitting, submit } = useForm({
  initial: () => ({
    ...emptyDocument(),
    ...(known && {
      title: known.title,
      category: known.category,
      tags: known.tags.join(', '),
    }),
  }),
  schema: documentSchema,
  submit: async (body) => {
    outcome.value = null
    await api.updateDocument(docId, body)
    outcome.value = 'replaced'
    void invalidateSearches(queryClient)
  },
})

function onDeleted(): void {
  outcome.value = 'deleted'
  void invalidateSearches(queryClient)
}
</script>

<template>
  <h1>Replace or delete a document</h1>
  <p class="lead">
    Document <span class="doc-id">{{ docId }}</span>
  </p>

  <div class="page-body sections">
    <BaseAlert v-if="outcome === 'deleted'" tone="success">
      <p>The document is deleted. Searches and answers no longer use it.</p>
      <p><RouterLink :to="{ name: 'document-new' }">Add a document</RouterLink></p>
    </BaseAlert>
    <template v-else>
      <BaseAlert tone="warning">
        This replaces the whole document, including who can use it. The current text and roles can't
        be shown here, so enter all of them again.
      </BaseAlert>
      <BaseForm class="sections" :submit="submit" :error="formError">
        <DocumentFields v-model="values" :errors="errors" />
        <div class="actions">
          <BaseButton type="submit" :busy="isSubmitting">
            {{ isSubmitting ? 'Replacing…' : 'Replace document' }}
          </BaseButton>
        </div>
      </BaseForm>
      <BaseAlert v-if="outcome === 'replaced'" tone="success">
        The document is replaced. Searches and answers use the new text.
      </BaseAlert>
      <DeleteDocument :doc-id="docId" @deleted="onDeleted" />
    </template>
  </div>
</template>

<style scoped>
.sections {
  display: grid;
  gap: var(--space-5);
}
</style>

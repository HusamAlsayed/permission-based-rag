<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { shallowRef } from 'vue'
import { useRouter } from 'vue-router'
import { z } from 'zod'

import { useApi, type IndexedDocument } from '@/api/client'
import { invalidateSearches } from '@/features/search/search-cache'
import { documentId } from '@/shared/forms/fields'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import FormField from '@/shared/ui/FormField.vue'

import { emptyDocument, newDocumentSchema } from './document-form'
import DocumentFields from './DocumentFields.vue'

const api = useApi()
const queryClient = useQueryClient()
const router = useRouter()
const added = shallowRef<IndexedDocument | null>(null)

const document = useForm({
  initial: () => ({ ...emptyDocument(), doc_id: '' }),
  schema: newDocumentSchema,
  submit: async (body) => {
    added.value = null
    added.value = await api.createDocument(body)
    document.reset()
    void invalidateSearches(queryClient)
  },
})

const existing = useForm({
  initial: () => ({ doc_id: '' }),
  schema: z.object({ doc_id: documentId }),
  submit: async ({ doc_id }) => {
    await router.push({ name: 'document-edit', params: { docId: doc_id } })
  },
})
</script>

<template>
  <h1>Add a document</h1>
  <p class="lead">Its text becomes available to searches and answers right away.</p>

  <div class="page-body sections">
    <BaseForm class="sections" :submit="document.submit" :error="document.formError.value">
      <DocumentFields v-model="document.values" :errors="document.errors.value">
        <FormField
          v-slot="{ control }"
          label="Document ID (optional)"
          hint="Generated if you leave it empty. It can't be changed later."
          :error="document.errors.value.doc_id"
        >
          <input
            v-bind="control"
            v-model="document.values.doc_id"
            class="input"
            placeholder="eng-rollout-001"
            autocapitalize="none"
            spellcheck="false"
          />
        </FormField>
      </DocumentFields>
      <div class="actions">
        <BaseButton type="submit" :busy="document.isSubmitting.value">
          {{ document.isSubmitting.value ? 'Adding…' : 'Add document' }}
        </BaseButton>
      </div>
    </BaseForm>
    <BaseAlert v-if="added" tone="success">
      <p>
        Added as <span class="doc-id">{{ added.doc_id }}</span>, split into
        {{ added.chunks_indexed }} {{ added.chunks_indexed === 1 ? 'passage' : 'passages' }}. Keep
        the ID: you need it to replace or delete the document.
      </p>
    </BaseAlert>

    <section class="existing stack">
      <h2>Replace or delete an existing document</h2>
      <BaseForm class="stack" :submit="existing.submit" :error="existing.formError.value">
        <FormField
          v-slot="{ control }"
          label="ID of the document"
          hint="Search results show it below each passage."
          :error="existing.errors.value.doc_id"
        >
          <input
            v-bind="control"
            v-model="existing.values.doc_id"
            class="input"
            autocapitalize="none"
            spellcheck="false"
          />
        </FormField>
        <div class="actions">
          <BaseButton type="submit" variant="secondary">Open</BaseButton>
        </div>
      </BaseForm>
    </section>
  </div>
</template>

<style scoped>
.sections {
  display: grid;
  gap: var(--space-5);
}

.existing {
  margin-top: var(--space-5);
  padding-top: var(--space-6);
  border-top: 1px solid var(--color-line);
}
</style>

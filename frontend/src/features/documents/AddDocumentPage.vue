<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { shallowRef } from 'vue'

import { useApi, type IndexedDocument } from '@/api/client'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import FormField from '@/shared/ui/FormField.vue'

import { emptyDocument, newDocumentSchema } from './document-form'
import DocumentFields from './DocumentFields.vue'
import { invalidateDocuments } from './documents-cache'

const api = useApi()
const queryClient = useQueryClient()
const added = shallowRef<IndexedDocument | null>(null)

const document = useForm({
  initial: () => ({ ...emptyDocument(), doc_id: '' }),
  schema: newDocumentSchema,
  submit: async (body) => {
    added.value = null
    added.value = await api.createDocument(body)
    document.reset()
    void invalidateDocuments(queryClient)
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
        {{ added.chunks_indexed }} {{ added.chunks_indexed === 1 ? 'passage' : 'passages' }}.
      </p>
      <p><RouterLink :to="{ name: 'documents' }">See all documents</RouterLink></p>
    </BaseAlert>
  </div>
</template>

<style scoped>
.sections {
  display: grid;
  gap: var(--space-5);
}
</style>

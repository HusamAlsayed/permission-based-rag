<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { useApi, type StoredDocument } from '@/api/client'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'

import { documentSchema } from './document-form'
import DocumentFields from './DocumentFields.vue'
import { invalidateDocuments } from './documents-cache'

/** Only the first `stored` counts: a later one must not overwrite what the user typed. */
const { stored } = defineProps<{ stored: StoredDocument }>()

const api = useApi()
const queryClient = useQueryClient()
const isSaved = ref(false)

const { values, errors, formError, isSubmitting, submit } = useForm({
  initial: () => ({
    title: stored.document.title,
    category: stored.document.category,
    tags: stored.document.tags.join(', '),
    allowed_roles: [...stored.document.allowed_roles],
    content: stored.content ?? '',
  }),
  schema: documentSchema,
  submit: async (body) => {
    isSaved.value = false
    await api.updateDocument(stored.document.doc_id, body)
    isSaved.value = true
    void invalidateDocuments(queryClient)
  },
})
</script>

<template>
  <BaseAlert v-if="stored.content === null && !isSaved" tone="warning">
    The text of this document was not kept when it was added, so it can't be shown here. Enter all
    of it again to save changes.
  </BaseAlert>
  <BaseForm class="sections" :submit="submit" :error="formError">
    <DocumentFields v-model="values" :errors="errors" />
    <div class="actions">
      <BaseButton type="submit" :busy="isSubmitting">
        {{ isSubmitting ? 'Saving…' : 'Save changes' }}
      </BaseButton>
    </div>
  </BaseForm>
  <BaseAlert v-if="isSaved" tone="success">
    The changes are saved. Searches and answers use the new version.
  </BaseAlert>
</template>

<style scoped>
.sections {
  display: grid;
  gap: var(--space-5);
}
</style>

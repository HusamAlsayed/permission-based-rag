<script setup lang="ts">
import { nextTick, ref, useTemplateRef } from 'vue'

import { useApi } from '@/api/client'
import { describeError } from '@/api/errors'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'

const { docId } = defineProps<{ docId: string }>()
const emit = defineEmits<{ deleted: [] }>()

const api = useApi()
const isConfirming = ref(false)
const isDeleting = ref(false)
const error = ref<string | null>(null)
const question = useTemplateRef('question')

async function confirm(): Promise<void> {
  isConfirming.value = true
  await nextTick()
  question.value?.focus()
}

async function remove(): Promise<void> {
  if (isDeleting.value) return
  isDeleting.value = true
  error.value = null
  try {
    await api.deleteDocument(docId)
    emit('deleted')
  } catch (cause) {
    error.value = describeError(cause)
  } finally {
    isDeleting.value = false
  }
}
</script>

<template>
  <section class="stack">
    <h2>Delete</h2>
    <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
    <template v-if="isConfirming">
      <p ref="question" tabindex="-1">
        Delete <span class="doc-id">{{ docId }}</span> for everyone? This can't be undone.
      </p>
      <div class="actions">
        <BaseButton variant="danger" :busy="isDeleting" @click="remove">
          {{ isDeleting ? 'Deleting…' : 'Delete for everyone' }}
        </BaseButton>
        <BaseButton variant="secondary" @click="isConfirming = false">Keep document</BaseButton>
      </div>
    </template>
    <div v-else class="actions">
      <BaseButton variant="danger" @click="confirm">Delete document</BaseButton>
    </div>
  </section>
</template>

<style scoped>
section {
  margin-top: var(--space-5);
  padding-top: var(--space-6);
  border-top: 1px solid var(--color-line);
}

p:focus {
  outline: none;
}
</style>

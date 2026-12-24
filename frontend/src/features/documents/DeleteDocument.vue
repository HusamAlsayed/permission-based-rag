<script setup lang="ts">
import { nextTick, ref, useId, useTemplateRef } from 'vue'

import { useApi } from '@/api/client'
import { describeError } from '@/api/errors'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import IconButton from '@/shared/ui/IconButton.vue'

/** Deletes the document after asking. The slot can replace the button that starts it. */
const { docId, title } = defineProps<{ docId: string; title: string }>()
const emit = defineEmits<{ deleted: [] }>()

const api = useApi()
const id = useId()
const isOpen = ref(false)
const isDeleting = ref(false)
const error = ref<string | null>(null)
const dialog = useTemplateRef('dialog')

async function open(): Promise<void> {
  error.value = null
  isOpen.value = true
  await nextTick()
  dialog.value?.showModal()
}

async function remove(): Promise<void> {
  if (isDeleting.value) return
  isDeleting.value = true
  error.value = null
  try {
    await api.deleteDocument(docId)
    dialog.value?.close()
    emit('deleted')
  } catch (cause) {
    error.value = describeError(cause)
  } finally {
    isDeleting.value = false
  }
}
</script>

<template>
  <slot :open="open">
    <IconButton icon="delete" variant="danger" :label="`Delete ${title}`" @click="open" />
  </slot>
  <dialog v-if="isOpen" ref="dialog" :aria-labelledby="id" @close="isOpen = false">
    <div class="content">
      <h2 :id="id">Delete “{{ title }}”?</h2>
      <p>It is deleted for everyone. This can't be undone.</p>
      <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
      <div class="actions">
        <BaseButton variant="secondary" @click="dialog?.close()">Keep document</BaseButton>
        <BaseButton variant="danger" :busy="isDeleting" @click="remove">
          {{ isDeleting ? 'Deleting…' : 'Delete for everyone' }}
        </BaseButton>
      </div>
    </div>
  </dialog>
</template>

<style scoped>
dialog {
  width: min(30rem, calc(100vw - 2rem));
  padding: var(--space-5);
  border: 0;
  border-radius: var(--radius-large);
  background: var(--color-surface);
  color: var(--color-ink);
  box-shadow: var(--shadow);
}

dialog::backdrop {
  background: #0008;
}

.content {
  display: grid;
  gap: var(--space-4);
  overflow-wrap: anywhere;
}
</style>

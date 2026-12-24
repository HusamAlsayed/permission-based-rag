<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import { z } from 'zod'

import { useApi, type Photo } from '@/api/client'
import { useSessionStore } from '@/features/auth/session'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'

import OwnAvatar from './OwnAvatar.vue'
import { photoQuery, useOwnAvatar } from './own-profile'

const TYPES = ['image/jpeg', 'image/png', 'image/webp'] as const
const MAX_BYTES = 10_000_000

const api = useApi()
const queryClient = useQueryClient()
const session = useSessionStore()
const { photo } = useOwnAvatar()
const picker = useTemplateRef('picker')
const actions = useTemplateRef('actions')
const saved = ref<string | null>(null)

const upload = useForm<{ image: File | null }, { image: File | null }>({
  initial: () => ({ image: null }),
  schema: z.object({
    image: z
      .file()
      .mime([...TYPES], 'Choose a JPEG, PNG or WebP image.')
      .max(MAX_BYTES, 'Choose an image of at most 10 MB.')
      .nullable(),
  }),
  submit: async ({ image }) => {
    if (!image) return
    await save(async () => api.replacePhoto({ image: await toBase64(image) }))
    saved.value = 'Your photo is saved.'
  },
})
const removal = useForm({
  initial: () => ({}),
  schema: z.object({}),
  submit: async () => {
    await save(async () => {
      await api.deletePhoto()
      return { photo: null }
    })
    saved.value = 'Your photo is removed.'
    await nextTick()
    // The button that had the focus is gone.
    actions.value?.querySelector('button')?.focus()
  },
})

const isBusy = computed(() => upload.isSubmitting.value || removal.isSubmitting.value)
const error = computed(
  () => upload.errors.value.image ?? upload.formError.value ?? removal.formError.value,
)

async function save(change: () => Promise<Photo>): Promise<void> {
  const { queryKey } = photoQuery(api, session.email)
  const changed = await change()
  // A read that started before the change would bring the old photo back.
  await queryClient.cancelQueries({ queryKey })
  queryClient.setQueryData(queryKey, changed)
}

function choose(): void {
  if (!isBusy.value) picker.value?.click()
}

async function onChosen(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const image = input.files?.[0]
  // Otherwise choosing the same file again, after an error, would not be a change.
  input.value = ''
  if (!image) return
  removal.reset()
  saved.value = null
  upload.values.image = image
  await upload.submit()
}

async function remove(): Promise<void> {
  if (isBusy.value) return
  upload.reset()
  saved.value = null
  await removal.submit()
}

function toBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const url = reader.result as string
      resolve(url.slice(url.indexOf(',') + 1))
    }
    reader.onerror = () => {
      reject(reader.error ?? new Error('the file could not be read'))
    }
    reader.readAsDataURL(file)
  })
}
</script>

<template>
  <section class="stack card" aria-labelledby="photo-heading">
    <h2 id="photo-heading">Photo</h2>
    <div class="current">
      <OwnAvatar size="6rem" />
      <div class="stack">
        <p class="hint">
          {{ photo ? 'This is your photo.' : 'Without a photo, your initials are shown.' }}
          Use a JPEG, PNG or WebP image of at most 10 MB. It is cropped to a circle.
        </p>
        <div ref="actions" class="actions">
          <BaseButton variant="secondary" :busy="isBusy" @click="choose">
            {{ upload.isSubmitting.value ? 'Uploading…' : photo ? 'Change photo' : 'Add photo' }}
          </BaseButton>
          <BaseButton v-if="photo" variant="danger" :busy="isBusy" @click="remove">
            {{ removal.isSubmitting.value ? 'Removing…' : 'Remove photo' }}
          </BaseButton>
        </div>
      </div>
    </div>
    <!-- Opened by the button, which unlike a file input can be styled and labelled. -->
    <input
      ref="picker"
      type="file"
      :accept="TYPES.join()"
      aria-label="Photo file"
      hidden
      @change="onChosen"
    />
    <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
    <BaseAlert v-else-if="saved" tone="success">{{ saved }}</BaseAlert>
  </section>
</template>

<style scoped>
.current {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-5);
}

.current .stack {
  flex: 1 1 15rem;
  gap: var(--space-3);
}

.hint {
  color: var(--color-ink-soft);
  font-size: var(--text-small);
}
</style>

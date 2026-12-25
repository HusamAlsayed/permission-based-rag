<script setup lang="ts">
import { nextTick, useTemplateRef } from 'vue'

import BaseAlert from './BaseAlert.vue'

const {
  submit,
  error,
  success = null,
} = defineProps<{
  submit: () => Promise<void>
  error: string | null
  success?: string | null
}>()

const form = useTemplateRef('form')
const outcome = useTemplateRef('outcome')

async function onSubmit(): Promise<void> {
  await submit()
  await nextTick()
  const invalid = form.value?.querySelector<HTMLElement>('[aria-invalid="true"]')
  if (invalid) invalid.focus()
  // On a form longer than the screen the outcome would otherwise go unnoticed.
  else outcome.value?.scrollIntoView({ block: 'nearest' })
}
</script>

<template>
  <!-- novalidate: the schemas check the input, with messages of their own. -->
  <form ref="form" novalidate @submit.prevent="onSubmit">
    <slot />
    <div v-if="error ?? success" ref="outcome" class="outcome">
      <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
      <BaseAlert v-else tone="success">{{ success }}</BaseAlert>
    </div>
  </form>
</template>

<style scoped>
.outcome {
  scroll-margin-block: var(--space-5);
}
</style>

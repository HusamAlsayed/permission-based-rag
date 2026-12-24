<script setup lang="ts">
import { nextTick, useTemplateRef } from 'vue'

import BaseAlert from './BaseAlert.vue'

const { submit, error } = defineProps<{
  submit: () => Promise<void>
  error: string | null
}>()

const form = useTemplateRef('form')

async function onSubmit(): Promise<void> {
  await submit()
  await nextTick()
  form.value?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus()
}
</script>

<template>
  <!-- novalidate: the schemas check the input, with messages of their own. -->
  <form ref="form" novalidate @submit.prevent="onSubmit">
    <slot />
    <!-- Below the submit button, so it is in view on forms longer than the screen. -->
    <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
  </form>
</template>

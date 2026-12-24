<script setup lang="ts">
import { computed, useId } from 'vue'

const { label, hint, error } = defineProps<{
  label: string
  hint?: string | undefined
  error?: string | undefined
}>()

const id = useId()
/** Bind to the control: <input v-bind="control" class="input" />. */
const control = computed(() => ({
  id,
  'aria-invalid': error !== undefined,
  'aria-describedby':
    [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined,
}))
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}</label>
    <p v-if="hint" :id="`${id}-hint`" class="hint">{{ hint }}</p>
    <slot :control="control" />
    <p v-if="error" :id="`${id}-error`" class="error">{{ error }}</p>
  </div>
</template>

<style scoped>
.field {
  display: grid;
  align-content: start;
  gap: var(--space-1);
  min-width: 0;
}

label {
  font-weight: 600;
}

.hint,
.error {
  font-size: var(--text-small);
}

.hint {
  color: var(--color-ink-soft);
}

.error {
  color: var(--color-danger);
}
</style>

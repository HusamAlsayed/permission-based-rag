<script setup lang="ts">
import { useId } from 'vue'

import { ROLE_NAMES } from './permissions'
import { roleHue } from './role-color'

const { legend, hint, error } = defineProps<{
  legend: string
  hint: string
  error?: string | undefined
}>()
const selected = defineModel<string[]>({ required: true })
const id = useId()
/** Roles removed from the configuration stay visible, or nobody could take them off a document. */
const options = [...ROLE_NAMES, ...selected.value.filter((role) => !ROLE_NAMES.includes(role))]
</script>

<template>
  <fieldset :aria-describedby="error ? `${id}-hint ${id}-error` : `${id}-hint`">
    <legend>{{ legend }}</legend>
    <p :id="`${id}-hint`" class="hint">{{ hint }}</p>
    <div class="options">
      <label v-for="role in options" :key="role" :style="{ '--hue': roleHue(role) }">
        <input
          v-model="selected"
          type="checkbox"
          :value="role"
          :aria-invalid="error !== undefined"
        />
        {{ role }}
      </label>
    </div>
    <p v-if="error" :id="`${id}-error`" class="error">{{ error }}</p>
  </fieldset>
</template>

<style scoped>
legend {
  padding: 0;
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

.options {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr));
  gap: var(--space-2);
  margin-block: var(--space-2);
}

label {
  --role: light-dark(oklch(0.52 0.17 var(--hue)), oklch(0.8 0.12 var(--hue)));

  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-height: 2.75rem;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-line);
  border-radius: var(--radius);
  font-weight: 550;
  cursor: pointer;
  transition: background-color 0.15s;
}

label:hover {
  border-color: var(--role);
}

label:has(:checked) {
  border-color: var(--role);
  background: color-mix(in oklab, var(--role) 16%, var(--color-surface));
}

input {
  flex: none;
  width: 1.125rem;
  height: 1.125rem;
  margin: 0;
  border: 2px solid var(--role);
  border-radius: 4px;
  appearance: none;
  cursor: inherit;
}

input:checked {
  background: var(--role);
}

input:checked::after {
  display: block;
  width: 0.35rem;
  height: 0.65rem;
  margin: 0 auto;
  border: solid var(--color-surface);
  border-width: 0 2px 2px 0;
  content: '';
  rotate: 45deg;
}

/* High-contrast modes replace backgrounds, so leave the drawing to the browser. */
@media (forced-colors: active) {
  input {
    appearance: auto;
  }
}
</style>

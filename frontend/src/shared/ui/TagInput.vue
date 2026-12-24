<script setup lang="ts">
import { ref, useTemplateRef } from 'vue'

import BaseIcon from './BaseIcon.vue'

/** An input for several tags. Enter or a comma turns the typed text into one. */
defineOptions({ inheritAttrs: false })
const tags = defineModel<string[]>({ required: true })

const draft = ref('')
const input = useTemplateRef('input')

function add(): void {
  // The API stores tags in lower case.
  const typed = draft.value.split(',').map((tag) => tag.trim().toLowerCase())
  draft.value = ''
  const next = [...new Set([...tags.value, ...typed.filter(Boolean)])]
  if (next.length > tags.value.length) tags.value = next
}

function remove(tag: string): void {
  tags.value = tags.value.filter((other) => other !== tag)
  input.value?.focus()
}

function onKeydown(event: KeyboardEvent): void {
  // Enter also confirms a word in Japanese and other input methods.
  if (event.isComposing) return
  const isEmpty = draft.value.trim() === ''
  if (event.key === ',' || (event.key === 'Enter' && !isEmpty)) {
    // With nothing typed, Enter submits the form as in any other field.
    event.preventDefault()
    add()
  } else if (event.key === 'Backspace' && draft.value === '') {
    tags.value = tags.value.slice(0, -1)
  }
}
</script>

<template>
  <div class="input tags" @click.self="input?.focus()">
    <span v-for="tag in tags" :key="tag" class="tag">
      <span class="text">{{ tag }}</span>
      <button type="button" :aria-label="`Remove tag ${tag}`" @click="remove(tag)">
        <BaseIcon name="close" />
      </button>
    </span>
    <!-- Leaving the field adds what was typed, so the submit button does not ignore it. -->
    <input
      v-bind="$attrs"
      ref="input"
      v-model="draft"
      autocapitalize="none"
      autocomplete="off"
      @keydown="onKeydown"
      @blur="add"
    />
  </div>
</template>

<style scoped>
.tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-1);
  padding-block: calc(var(--space-2) - 1px);
  cursor: text;
}

.tags:focus-within {
  outline: 2px solid var(--color-accent);
}

.tags:has([aria-invalid='true']) {
  border-color: var(--color-danger);
}

.tag {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  padding-left: 0.6rem;
  border-radius: 99px;
  background: var(--color-accent-surface);
  color: var(--color-accent-strong);
  font-size: var(--text-small);
  font-weight: 600;
}

.text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

button {
  display: grid;
  flex: none;
  place-items: center;
  width: 1.625rem;
  height: 1.625rem;
  padding: 0;
  border: 0;
  border-radius: 99px;
  background: none;
  color: inherit;
  cursor: pointer;
}

button:hover {
  background: var(--color-hover);
}

button svg {
  width: 0.875rem;
  height: 0.875rem;
}

input {
  flex: 1 1 5rem;
  min-width: 0;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
}

input:focus {
  outline: none;
}

input::placeholder {
  color: var(--color-ink-soft);
  opacity: 0.8;
}
</style>

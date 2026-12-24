<script setup lang="ts">
import { nextTick, onUnmounted, shallowRef, useTemplateRef } from 'vue'
import { z } from 'zod'

import { useApi, type Answer } from '@/api/client'
import { optionalLabel, queryText } from '@/shared/forms/fields'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import CopyButton from '@/shared/ui/CopyButton.vue'
import FormField from '@/shared/ui/FormField.vue'
import MarkdownText from '@/shared/ui/MarkdownText.vue'

import SourceList from './SourceList.vue'

const api = useApi()
const result = shallowRef<{ question: string; answer: Answer } | null>(null)
const questionField = useTemplateRef('questionField')
let request: AbortController | undefined

const starters = [
  { label: 'Find a rule', text: 'What do our documents say about ' },
  { label: 'Draft a checklist', text: 'Write a checklist for ' },
  { label: 'Get a summary', text: 'Summarize our guidance on ' },
]

const { values, errors, formError, isSubmitting, submit } = useForm({
  initial: () => ({ question: '', category: '' }),
  schema: z.object({
    question: queryText('Enter a question, or describe what to write.'),
    category: optionalLabel,
  }),
  submit: async (body) => {
    const { signal } = (request = new AbortController())
    result.value = null
    try {
      result.value = { question: body.question, answer: await api.createAnswer(body, signal) }
    } catch (error) {
      if (!signal.aborted) throw error
    }
  },
})

function cancel(): void {
  request?.abort()
}
onUnmounted(cancel)

async function startWith(text: string): Promise<void> {
  values.question = text
  await nextTick()
  questionField.value?.focus()
}
</script>

<template>
  <h1>Ask your documents</h1>
  <p class="lead">
    Get an answer, or have something written, from the documents your roles can see. Answers quote
    the passages they rely on.
  </p>

  <BaseForm class="ask page-body" :submit="submit" :error="formError">
    <div class="composer card">
      <FormField v-slot="{ control }" label="Question or request" :error="errors.question">
        <textarea
          v-bind="control"
          ref="questionField"
          v-model="values.question"
          class="question"
          rows="3"
          placeholder="Draft a rollout checklist for a breaking API change"
          @keydown.ctrl.enter.prevent="submit"
          @keydown.meta.enter.prevent="submit"
        />
      </FormField>
      <div class="toolbar">
        <FormField
          v-slot="{ control }"
          class="category"
          label="Category (optional)"
          :error="errors.category"
        >
          <input
            v-bind="control"
            v-model="values.category"
            class="input"
            placeholder="All categories"
            autocapitalize="none"
          />
        </FormField>
        <div class="actions">
          <BaseButton v-if="isSubmitting" variant="secondary" @click="cancel">Cancel</BaseButton>
          <BaseButton type="submit" :busy="isSubmitting">
            {{ isSubmitting ? 'Writing the answer…' : 'Ask' }}
          </BaseButton>
        </div>
      </div>
    </div>
    <div v-if="!isSubmitting && !result" class="actions" role="group" aria-label="Ways to start">
      <button
        v-for="starter in starters"
        :key="starter.label"
        type="button"
        class="starter"
        @click="startWith(starter.text)"
      >
        {{ starter.label }}
      </button>
    </div>
    <div v-if="isSubmitting" class="reading card">
      <p role="status">Reading your documents. Long answers can take a minute or two.</p>
      <span v-for="line in 4" :key="line" class="line" />
    </div>
  </BaseForm>

  <article v-if="result" class="result" aria-label="Answer">
    <div class="answer card">
      <h2>{{ result.question }}</h2>
      <MarkdownText :text="result.answer.answer" />
      <BaseAlert v-if="result.answer.truncated" tone="warning">
        This answer reached the length limit and stops early. Ask for a shorter answer, or for one
        part at a time.
      </BaseAlert>
      <CopyButton :text="result.answer.answer" label="Copy answer" />
    </div>
    <SourceList :citations="result.answer.citations" />
  </article>
</template>

<style scoped>
.ask {
  display: grid;
  gap: var(--space-5);
  max-width: 52rem;
}

.composer {
  display: grid;
  gap: var(--space-4);
}

.composer:has(.question:focus-visible) {
  outline: 2px solid var(--color-accent);
}

.question {
  width: 100%;
  padding: var(--space-2) 0;
  border: 0;
  outline: none;
  background: none;
  color: var(--color-ink);
  font-size: 1.25rem;
  line-height: 1.45;
  resize: vertical;
}

.question::placeholder {
  color: var(--color-ink-soft);
  opacity: 0.8;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  justify-content: space-between;
  gap: var(--space-4);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-line);
}

.category {
  flex: 0 1 16rem;
}

.starter {
  min-height: 2.75rem;
  padding: var(--space-2) var(--space-4);
  border: 0;
  border-radius: 99px;
  background: var(--color-accent-surface);
  color: var(--color-accent-strong);
  font-weight: 600;
  cursor: pointer;
}

.starter:hover {
  background: var(--color-marker);
  color: var(--color-on-marker);
}

.reading {
  display: grid;
  gap: var(--space-3);
}

.line {
  height: 0.8rem;
  border-radius: 3px;
  background: linear-gradient(90deg, var(--color-marker) 50%, var(--color-hover) 50%) 100% / 200%;
  animation: read 3.2s ease-in-out infinite;
}

.line:nth-of-type(2) {
  width: 92%;
  animation-delay: 0.35s;
}

.line:nth-of-type(3) {
  width: 97%;
  animation-delay: 0.7s;
}

.line:nth-of-type(4) {
  width: 55%;
  animation-delay: 1.05s;
}

@keyframes read {
  40%,
  60% {
    background-position: 0;
  }
}

.result {
  display: grid;
  align-items: start;
  gap: var(--space-6);
  margin-top: var(--space-6);
}

.answer {
  display: grid;
  gap: var(--space-5);
  min-width: 0;
}

.answer h2 {
  max-width: var(--measure);
  font-size: 1.5rem;
  line-height: 1.2;
  overflow-wrap: anywhere;
}

@media (width >= 75rem) {
  .result {
    grid-template-columns: minmax(0, 1fr) 20rem;
  }
}
</style>

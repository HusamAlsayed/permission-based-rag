<script setup lang="ts">
import { computed } from 'vue'

import { canChangeDocument } from '@/features/auth/permissions'
import RolePicker from '@/features/auth/RolePicker.vue'
import { useSessionStore } from '@/features/auth/session'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import FormField from '@/shared/ui/FormField.vue'

import type { DocumentInput } from './document-form'

const { errors } = defineProps<{ errors: Partial<Record<string, string>> }>()
const values = defineModel<DocumentInput>({ required: true })

const session = useSessionStore()
/** The API allows sharing with any role, including only ones the author does not have. */
const locksOutAuthor = computed(
  () =>
    values.value.allowed_roles.length > 0 &&
    !canChangeDocument(session.roles, values.value.allowed_roles),
)
</script>

<template>
  <div class="columns">
    <div class="card fields">
      <FormField v-slot="{ control }" label="Title" :error="errors.title">
        <input v-bind="control" v-model="values.title" class="input title" />
      </FormField>
      <FormField
        v-slot="{ control }"
        label="Text"
        hint="Plain text or Markdown."
        :error="errors.content"
      >
        <textarea v-bind="control" v-model="values.content" class="input" rows="18" />
      </FormField>
    </div>
    <div class="card fields">
      <RolePicker
        v-model="values.allowed_roles"
        legend="Who can use this document"
        hint="Nobody else finds it in searches or gets answers from it. Administrators always can."
        :error="errors.allowed_roles"
      />
      <BaseAlert v-if="locksOutAuthor" tone="warning">
        None of these is a role you can edit with, so you won't be able to change or delete this
        document later.
      </BaseAlert>
      <FormField v-slot="{ control }" label="Category" :error="errors.category">
        <input v-bind="control" v-model="values.category" class="input" autocapitalize="none" />
      </FormField>
      <FormField v-slot="{ control }" label="Tags (optional)" :error="errors.tags">
        <input
          v-bind="control"
          v-model="values.tags"
          class="input"
          placeholder="api, rollout"
          autocapitalize="none"
        />
      </FormField>
      <slot />
    </div>
  </div>
</template>

<style scoped>
.columns {
  display: grid;
  align-items: start;
  gap: var(--space-5);
}

.fields {
  display: grid;
  gap: var(--space-5);
  min-width: 0;
}

.title {
  min-height: 3.25rem;
  font: 650 1.375rem / 1.3 var(--font-display);
}

@media (width >= 75rem) {
  .columns {
    grid-template-columns: minmax(0, 1fr) 21.5rem;
  }
}
</style>

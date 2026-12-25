<script setup lang="ts">
import { ref } from 'vue'

import { useApi, type Profile } from '@/api/client'
import { useForm } from '@/shared/forms/use-form'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import FormField from '@/shared/ui/FormField.vue'

import { profileSchema } from './profile-form'

const { profile } = defineProps<{ profile: Profile }>()

const api = useApi()
const success = ref<string | null>(null)

const { values, errors, formError, isSubmitting, submit } = useForm({
  initial: () => ({
    full_name: profile.full_name,
    current_password: '',
    new_password: '',
    confirmation: '',
  }),
  schema: profileSchema,
  submit: async (body) => {
    success.value = null
    const sent = { ...values }
    const { full_name } = await api.updateProfile(body)
    const saved = { full_name, current_password: '', new_password: '', confirmation: '' }
    // Keep what the user typed in the meantime.
    for (const field of [
      'full_name',
      'current_password',
      'new_password',
      'confirmation',
    ] as const) {
      if (values[field] === sent[field]) values[field] = saved[field]
    }
    success.value = body.new_password
      ? 'Your new password is saved. Use it the next time you sign in.'
      : 'Your name is saved.'
  },
})
</script>

<template>
  <BaseForm
    class="stack card"
    :submit="submit"
    :error="formError"
    :success="success"
    @input="success = null"
  >
    <FormField v-slot="{ control }" label="Email" hint="Your email can't be changed.">
      <input
        v-bind="control"
        class="input"
        type="email"
        autocomplete="username"
        :value="profile.email"
        readonly
      />
    </FormField>
    <FormField v-slot="{ control }" label="Full name" :error="errors.full_name">
      <input v-bind="control" v-model="values.full_name" class="input" autocomplete="name" />
    </FormField>
    <fieldset class="stack">
      <legend>Change password</legend>
      <p class="hint">Leave these empty to keep your password.</p>
      <FormField v-slot="{ control }" label="Current password" :error="errors.current_password">
        <input
          v-bind="control"
          v-model="values.current_password"
          class="input"
          type="password"
          autocomplete="current-password"
        />
      </FormField>
      <FormField
        v-slot="{ control }"
        label="New password"
        hint="At least 8 characters."
        :error="errors.new_password"
      >
        <input
          v-bind="control"
          v-model="values.new_password"
          class="input"
          type="password"
          autocomplete="new-password"
        />
      </FormField>
      <FormField v-slot="{ control }" label="Repeat new password" :error="errors.confirmation">
        <input
          v-bind="control"
          v-model="values.confirmation"
          class="input"
          type="password"
          autocomplete="new-password"
        />
      </FormField>
    </fieldset>
    <div class="actions">
      <BaseButton type="submit" :busy="isSubmitting">
        {{ isSubmitting ? 'Saving…' : 'Save changes' }}
      </BaseButton>
    </div>
  </BaseForm>
</template>

<style scoped>
legend {
  padding: 0;
  font-family: var(--font-display);
  font-size: var(--text-heading);
  font-weight: 650;
}

.hint {
  color: var(--color-ink-soft);
  font-size: var(--text-small);
}

.input[readonly] {
  background: var(--color-page);
  color: var(--color-ink-soft);
}
</style>

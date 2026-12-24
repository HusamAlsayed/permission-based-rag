<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { z } from 'zod'

import { useApi } from '@/api/client'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import FormField from '@/shared/ui/FormField.vue'

import AuthLayout from './AuthLayout.vue'
import { invitationTokenFrom } from './invitation-link'

const api = useApi()
const route = useRoute()

const token = computed(() => invitationTokenFrom(route.hash))
const isDone = ref(false)

const { values, errors, formError, isSubmitting, submit } = useForm({
  initial: () => ({ password: '', confirmation: '' }),
  schema: z
    .object({
      password: z
        .string()
        .min(8, 'Use at least 8 characters.')
        .max(128, 'Use at most 128 characters.'),
      confirmation: z.string(),
    })
    .refine((input) => input.password === input.confirmation, {
      path: ['confirmation'],
      error: 'The passwords are different.',
    }),
  submit: async ({ password }) => {
    await api.resetPassword({ invitation_token: token.value ?? '', password })
    isDone.value = true
  },
})
</script>

<template>
  <AuthLayout heading="Set your password">
    <BaseAlert v-if="isDone" tone="success">
      <p>Your password is set.</p>
      <p><RouterLink :to="{ name: 'login' }">Sign in</RouterLink></p>
    </BaseAlert>
    <BaseAlert v-else-if="token === null" tone="error">
      This invitation link is incomplete. Copy the whole link, or ask an administrator for a new
      one.
    </BaseAlert>
    <BaseForm v-else class="stack" :submit="submit" :error="formError">
      <FormField
        v-slot="{ control }"
        label="New password"
        hint="At least 8 characters."
        :error="errors.password"
      >
        <input
          v-bind="control"
          v-model="values.password"
          class="input"
          type="password"
          autocomplete="new-password"
        />
      </FormField>
      <FormField v-slot="{ control }" label="Repeat password" :error="errors.confirmation">
        <input
          v-bind="control"
          v-model="values.confirmation"
          class="input"
          type="password"
          autocomplete="new-password"
        />
      </FormField>
      <BaseButton type="submit" :busy="isSubmitting">
        {{ isSubmitting ? 'Setting password…' : 'Set password' }}
      </BaseButton>
    </BaseForm>
  </AuthLayout>
</template>

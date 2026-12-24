<script setup lang="ts">
import { computed, shallowRef } from 'vue'
import { useRouter } from 'vue-router'
import { z } from 'zod'

import { useApi, type Invitation } from '@/api/client'
import { invitationLocation } from '@/features/auth/invitation-link'
import { ROLE_NAMES } from '@/features/auth/permissions'
import { email } from '@/shared/forms/fields'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import BaseSelect from '@/shared/ui/BaseSelect.vue'
import CopyButton from '@/shared/ui/CopyButton.vue'
import FormField from '@/shared/ui/FormField.vue'

const api = useApi()
const router = useRouter()
const invitation = shallowRef<Invitation | null>(null)

const link = computed(() => {
  if (!invitation.value) return ''
  const { href } = router.resolve(invitationLocation(invitation.value.invitation_token))
  return new URL(href, window.location.origin).href
})
const expiry = computed(() =>
  invitation.value
    ? new Intl.DateTimeFormat(undefined, { dateStyle: 'long', timeStyle: 'short' }).format(
        new Date(invitation.value.expires_at),
      )
    : '',
)

const { values, errors, formError, isSubmitting, submit, reset } = useForm({
  initial: () => ({ email: '', full_name: '', position: '' }),
  schema: z.object({
    email,
    full_name: z.string().trim().min(1, 'Enter a name.').max(200, 'Use at most 200 characters.'),
    position: z.string().min(1, 'Choose a role.'),
  }),
  submit: async (body) => {
    invitation.value = null
    invitation.value = await api.inviteUser(body)
    reset()
  },
})
</script>

<template>
  <h1>Invite someone</h1>
  <p class="lead">
    You get a link to send them. They open it to set a password. To reset the password of someone
    who already has an account, invite them again.
  </p>

  <div class="page-body stack">
    <BaseForm class="stack card" :submit="submit" :error="formError">
      <FormField v-slot="{ control }" label="Email" :error="errors.email">
        <input
          v-bind="control"
          v-model="values.email"
          class="input"
          type="email"
          autocomplete="off"
        />
      </FormField>
      <FormField v-slot="{ control }" label="Full name" :error="errors.full_name">
        <input v-bind="control" v-model="values.full_name" class="input" autocomplete="off" />
      </FormField>
      <FormField
        v-slot="{ control }"
        label="Role"
        hint="Decides which documents they can use. It replaces the role of an existing account."
        :error="errors.position"
      >
        <BaseSelect v-bind="control" v-model="values.position">
          <option value="" disabled>Choose a role</option>
          <option v-for="role in ROLE_NAMES" :key="role" :value="role">{{ role }}</option>
        </BaseSelect>
      </FormField>
      <div class="actions">
        <BaseButton type="submit" :busy="isSubmitting">
          {{ isSubmitting ? 'Creating link…' : 'Create invitation link' }}
        </BaseButton>
      </div>
    </BaseForm>
    <BaseAlert v-if="invitation" tone="success">
      <p>
        Send this link to {{ invitation.email }} yourself; no email goes out. It works once, until
        {{ expiry }}, and isn't shown again.
      </p>
      <input class="input" :value="link" readonly aria-label="Invitation link" />
      <CopyButton :text="link" label="Copy link" />
    </BaseAlert>
  </div>
</template>

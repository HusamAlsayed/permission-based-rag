import { computed, reactive, ref, shallowRef, toRaw } from 'vue'
import type { z } from 'zod'

import { ApiError, describeError, toSentence } from '@/api/errors'

export interface FormOptions<Input extends object, Output> {
  initial: () => Input
  schema: z.ZodType<Output, Input>
  submit: (values: Output) => Promise<void>
}

/**
 * Validates with `schema`, submits, and shows what the API rejects next to the field it
 * rejects. `values` hold what the inputs contain; `submit` gets what the schema returns.
 */
export function useForm<Input extends object, Output>(options: FormOptions<Input, Output>) {
  const values = reactive<Input>(options.initial())
  const errors = shallowRef<Partial<Record<string, string>>>({})
  const formError = ref<string | null>(null)
  const isSubmitting = ref(false)

  async function submit(): Promise<void> {
    if (isSubmitting.value) return
    errors.value = {}
    formError.value = null

    const parsed = options.schema.safeParse(toRaw(values))
    if (!parsed.success) {
      showIssues(parsed.error.issues.map((i) => ({ field: String(i.path[0]), text: i.message })))
      return
    }
    isSubmitting.value = true
    try {
      await options.submit(parsed.data)
    } catch (error) {
      if (error instanceof ApiError && error.fieldViolations.length > 0) {
        showIssues(
          error.fieldViolations.map((violation) => ({
            field: violation.field.split(/[.[]/, 1)[0] ?? '',
            text: toSentence(violation.description),
          })),
        )
      } else {
        formError.value = describeError(error)
      }
    } finally {
      isSubmitting.value = false
    }
  }

  function showIssues(issues: readonly { field: string; text: string }[]): void {
    const byField: Partial<Record<string, string>> = {}
    const unplaced: string[] = []
    for (const { field, text } of issues) {
      if (field in values) byField[field] ??= text
      else unplaced.push(field ? `${field}: ${text}` : text)
    }
    errors.value = byField
    formError.value = unplaced.length > 0 ? unplaced.join(' ') : null
  }

  function reset(): void {
    Object.assign(values, options.initial())
    errors.value = {}
    formError.value = null
  }

  return {
    values,
    errors: computed(() => errors.value),
    formError: computed(() => formError.value),
    isSubmitting: computed(() => isSubmitting.value),
    submit,
    reset,
  }
}

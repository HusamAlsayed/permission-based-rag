import '@fontsource-variable/bricolage-grotesque/index.css'
import '@fontsource-variable/public-sans/index.css'
import '@/app/styles/tokens.css'
import '@/app/styles/base.css'

import { createWebHistory } from 'vue-router'

import { createRagApp } from '@/app/create-app'

const { app } = createRagApp({
  history: createWebHistory(import.meta.env.BASE_URL),
  apiBaseUrl: window.location.origin,
})
app.mount('#app')

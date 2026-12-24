import {
  createRouter,
  type RouteLocationRaw,
  type Router,
  type RouterHistory,
  type RouteRecordRaw,
} from 'vue-router'

import type { Permission } from '@/features/auth/permissions'
import type { useSessionStore } from '@/features/auth/session'

import AppShell from './AppShell.vue'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    /** Routes need a session unless they say otherwise, so a forgotten entry fails closed. */
    access?: 'public'
    permission?: Permission
    /** The menu entry to highlight on a page that has none of its own. */
    menu?: string
  }
}

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/features/auth/LoginPage.vue'),
    meta: { title: 'Sign in', access: 'public' },
  },
  {
    path: '/accept-invitation',
    name: 'accept-invitation',
    component: () => import('@/features/auth/AcceptInvitationPage.vue'),
    meta: { title: 'Set your password', access: 'public' },
  },
  {
    path: '/',
    component: AppShell,
    children: [
      { path: '', redirect: { name: 'ask' } },
      {
        path: 'ask',
        name: 'ask',
        component: () => import('@/features/answers/AskPage.vue'),
        meta: { title: 'Ask', permission: 'documents.read' },
      },
      {
        path: 'search',
        name: 'search',
        component: () => import('@/features/search/SearchPage.vue'),
        meta: { title: 'Search', permission: 'documents.read' },
      },
      {
        path: 'documents',
        name: 'documents',
        component: () => import('@/features/documents/DocumentsPage.vue'),
        meta: { title: 'Documents', permission: 'documents.read' },
      },
      {
        path: 'documents/new',
        name: 'document-new',
        component: () => import('@/features/documents/AddDocumentPage.vue'),
        meta: { title: 'Add a document', permission: 'documents.write', menu: 'documents' },
      },
      {
        path: 'documents/:docId',
        name: 'document',
        component: () => import('@/features/documents/DocumentPage.vue'),
        props: true,
        meta: { title: 'Document', permission: 'documents.read', menu: 'documents' },
      },
      {
        path: 'documents/:docId/edit',
        name: 'document-edit',
        component: () => import('@/features/documents/EditDocumentPage.vue'),
        props: true,
        meta: { title: 'Edit a document', permission: 'documents.write', menu: 'documents' },
      },
      {
        path: 'invitations/new',
        name: 'invite',
        component: () => import('@/features/invitations/InvitePage.vue'),
        meta: { title: 'Invite someone', permission: 'users.invite' },
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('@/features/profile/ProfilePage.vue'),
        meta: { title: 'Your profile' },
      },
      {
        path: 'forbidden',
        name: 'forbidden',
        component: () => import('./ForbiddenPage.vue'),
        meta: { title: 'No access' },
      },
      {
        path: ':path(.*)*',
        name: 'not-found',
        component: () => import('./NotFoundPage.vue'),
        meta: { title: 'Page not found' },
      },
    ],
  },
]

type Session = ReturnType<typeof useSessionStore>

export function createAppRouter(history: RouterHistory, session: Session): Router {
  const router = createRouter({
    history,
    routes,
    // Its replacement still ships as vue-router/experimental.
    // eslint-disable-next-line @typescript-eslint/no-deprecated
    scrollBehavior: (_to, _from, savedPosition) => savedPosition ?? { top: 0 },
  })

  router.beforeEach((to) => {
    session.endIfExpired()
    if (to.name === 'login' && session.isActive) return { name: 'ask' }
    if (to.meta.access === 'public') return true
    if (!session.isActive) return loginLocation(to.fullPath)
    if (to.meta.permission && !session.can(to.meta.permission)) return { name: 'forbidden' }
    return true
  })

  router.afterEach((to) => {
    document.title = to.meta.title ? `${to.meta.title} · Best Practices` : 'Best Practices'
  })
  return router
}

export function loginLocation(returnTo?: string): RouteLocationRaw {
  const isWorthKeeping = returnTo !== undefined && returnTo !== '/'
  return { name: 'login', query: isWorthKeeping ? { redirect: returnTo } : {} }
}

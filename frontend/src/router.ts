/** Маршруты приложения (hash-история: бэкенд не отдаёт SPA fallback). */

import { createRouter, createWebHashHistory } from 'vue-router'

import AccountsPage from './pages/AccountsPage.vue'
import CategoriesPage from './pages/CategoriesPage.vue'
import DashboardPage from './pages/DashboardPage.vue'
import RecurringPage from './pages/RecurringPage.vue'
import SettingsPage from './pages/SettingsPage.vue'
import TransactionsPage from './pages/TransactionsPage.vue'

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'dashboard', component: DashboardPage },
    { path: '/transactions', name: 'transactions', component: TransactionsPage },
    { path: '/accounts', name: 'accounts', component: AccountsPage },
    { path: '/categories', name: 'categories', component: CategoriesPage },
    { path: '/recurring', name: 'recurring', component: RecurringPage },
    { path: '/settings', name: 'settings', component: SettingsPage },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})
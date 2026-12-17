/**
 * Маршруты приложения. История — memory: адрес в браузере всегда
 * остаётся http://ip:port/ без «пересылок» вида /#/transactions
 * (как в HomeTracker), а переключение страниц идёт внутри приложения.
 */

import { createMemoryHistory, createRouter } from 'vue-router'

import AccountsPage from './pages/AccountsPage.vue'
import CategoriesPage from './pages/CategoriesPage.vue'
import DashboardPage from './pages/DashboardPage.vue'
import RecurringPage from './pages/RecurringPage.vue'
import SettingsPage from './pages/SettingsPage.vue'
import TransactionsPage from './pages/TransactionsPage.vue'

export const router = createRouter({
  history: createMemoryHistory(),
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
import { createRouter, createWebHistory } from 'vue-router';
import HomeView from '../views/HomeView.vue';
import ChatView from '../views/ChatView.vue';
import LoginView from '../views/LoginView.vue';
import DocumentsView from '../views/DocumentsView.vue';
import { useUserStore } from '../stores/user';

const routes = [
  { path: '/', component: HomeView },
  { path: '/login', component: LoginView },
  { path: '/chat/:conversationId?', component: ChatView, meta: { requiresAuth: true } },
  { path: '/documents', component: DocumentsView, meta: { requiresAuth: true } },
];

export const router = createRouter({
  history: createWebHistory(),
  routes,
});

// 路由守卫：需要登录的路由未登录时跳转 /login
router.beforeEach((to) => {
  const userStore = useUserStore();
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } };
  }
  return true;
});
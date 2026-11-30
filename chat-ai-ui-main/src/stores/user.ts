import { defineStore } from 'pinia';
import { getMe, login, register, type UserOut } from '../api/user';

interface UserState {
  token: string | null;
  refreshToken: string | null;
  user: UserOut | null;
}

export const useUserStore = defineStore('user', {
  state: (): UserState => ({
    token: localStorage.getItem('access_token'),
    refreshToken: localStorage.getItem('refresh_token'),
    user: null,
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
    username: (state) => state.user?.username ?? null,
  },
  actions: {
    persist(token: string, refreshToken: string | null, user: UserOut) {
      this.token = token;
      this.refreshToken = refreshToken;
      this.user = user;
      localStorage.setItem('access_token', token);
      if (refreshToken) localStorage.setItem('refresh_token', refreshToken);
    },
    async login(username: string, password: string) {
      const data = await login({ username, password });
      this.persist(data.access_token, null, data.user);
    },
    async register(username: string, password: string, fullName?: string) {
      const data = await register({ username, password, full_name: fullName });
      this.persist(data.access_token, null, data.user);
    },
    async restoreUser() {
      if (!this.token) return;
      try {
        this.user = await getMe();
      } catch {
        this.logout();
      }
    },
    logout() {
      this.token = null;
      this.refreshToken = null;
      this.user = null;
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
    },
  },
});
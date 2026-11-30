import { defineStore } from 'pinia';

interface UserState {
  token: string | null;
  refreshToken: string | null;
  username: string | null;
  role: string | null;
}

// 阶段0：最小用户 store 占位，阶段1 加入登录/注册与持久化。
export const useUserStore = defineStore('user', {
  state: (): UserState => ({
    token: null,
    refreshToken: null,
    username: null,
    role: null,
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
  },
  actions: {
    logout() {
      this.token = null;
      this.refreshToken = null;
      this.username = null;
      this.role = null;
    },
  },
});
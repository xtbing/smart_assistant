import axios from 'axios';

export interface UserOut {
  id: number;
  username: string;
  full_name: string;
  role: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserOut;
}

// axios 实例：基址走 vite 代理到 main_service，请求自动携带 Bearer token
export const api = axios.create({
  baseURL: '/',
  timeout: 30000,
});

// 请求拦截器：附加 Authorization 头
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function register(payload: {
  username: string;
  password: string;
  full_name?: string;
}): Promise<TokenResponse> {
  const res = await api.post<TokenResponse>('/users/register', payload);
  return res.data;
}

export async function login(payload: {
  username: string;
  password: string;
}): Promise<TokenResponse> {
  const res = await api.post<TokenResponse>('/users/login', payload);
  return res.data;
}

export async function getMe(): Promise<UserOut> {
  const res = await api.get<UserOut>('/users/me');
  return res.data;
}
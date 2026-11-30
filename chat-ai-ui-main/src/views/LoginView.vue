<script setup lang="ts">
import { ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { useUserStore } from '../stores/user';

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

const mode = ref<'login' | 'register'>('login');
const username = ref('');
const password = ref('');
const fullName = ref('');
const loading = ref(false);

async function submit() {
  if (!username.value || !password.value) {
    ElMessage.warning('请输入用户名和密码');
    return;
  }
  loading.value = true;
  try {
    if (mode.value === 'login') {
      await userStore.login(username.value, password.value);
    } else {
      await userStore.register(username.value, password.value, fullName.value);
    }
    ElMessage.success('登录成功');
    const redirect = (route.query.redirect as string) || '/chat';
    router.push(redirect);
  } catch (e: any) {
    const detail = e?.response?.data?.detail ?? '请求失败';
    ElMessage.error(detail);
  } finally {
    loading.value = false;
  }
}

function switchMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login';
}
</script>

<template>
  <div class="flex h-full items-center justify-center bg-gray-50">
    <div class="w-full max-w-sm rounded-xl bg-white p-8 shadow">
      <h1 class="mb-6 text-center text-2xl font-bold text-gray-800">Smart Assistant</h1>

      <el-form label-position="top" @submit.prevent="submit">
        <el-form-item label="用户名">
          <el-input v-model="username" placeholder="请输入用户名" />
        </el-form-item>

        <el-form-item v-if="mode === 'register'" label="昵称">
          <el-input v-model="fullName" placeholder="请输入昵称（可选）" />
        </el-form-item>

        <el-form-item label="密码">
          <el-input v-model="password" type="password" show-password placeholder="请输入密码" />
        </el-form-item>

        <el-button
          type="primary"
          class="w-full"
          :loading="loading"
          @click="submit"
        >
          {{ mode === 'login' ? '登录' : '注册' }}
        </el-button>
      </el-form>

      <div class="mt-4 text-center text-sm">
        <el-link type="primary" @click="switchMode">
          {{ mode === 'login' ? '没有账号？去注册' : '已有账号？去登录' }}
        </el-link>
      </div>
    </div>
  </div>
</template>
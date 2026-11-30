<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { fetchHealth } from '../api/health';

const router = useRouter();
const backendStatus = ref<'checking' | 'online' | 'offline'>('checking');

onMounted(async () => {
  try {
    await fetchHealth();
    backendStatus.value = 'online';
  } catch {
    backendStatus.value = 'offline';
  }
});
</script>

<template>
  <div class="flex h-full flex-col items-center justify-center gap-4 bg-gray-50">
    <h1 class="text-3xl font-bold text-gray-800">Smart Assistant</h1>
    <p class="text-gray-500">智能问答与写作助手系统</p>

    <div class="mt-4 flex items-center gap-2 rounded-lg border border-gray-200 bg-white px-4 py-2 shadow-sm">
      <span
        class="h-2.5 w-2.5 rounded-full"
        :class="{
          'bg-yellow-400': backendStatus === 'checking',
          'bg-green-500': backendStatus === 'online',
          'bg-red-500': backendStatus === 'offline',
        }"
      ></span>
      <span class="text-sm text-gray-600">
        {{
          backendStatus === 'checking'
            ? '正在检查后端服务...'
            : backendStatus === 'online'
              ? '后端服务在线 (main_service :8000)'
              : '后端服务离线，请先启动 main_service'
        }}
      </span>
    </div>

    <el-button type="primary" @click="router.push('/chat')">进入对话</el-button>
  </div>
</template>
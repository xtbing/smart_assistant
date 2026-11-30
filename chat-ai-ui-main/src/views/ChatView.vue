<script setup lang="ts">
import { useRouter } from 'vue-router';

const router = useRouter();
</script>

<template>
  <div class="flex h-full flex-col items-center justify-center gap-4 bg-gray-50">
    <h1 class="text-2xl font-bold text-gray-800">对话页面</h1>
    <p class="text-gray-500">阶段0：此页面为路由占位，阶段1 将在此实现真正的聊天交互。</p>
    <el-button @click="router.push('/')">返回首页</el-button>
  </div>
</template>
<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { streamChat } from '../api/chat';
import { useUserStore } from '../stores/user';

const router = useRouter();
const userStore = useUserStore();

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

const messages = ref<ChatMessage[]>([]);
const input = ref('');
const sending = ref(false);
const conversationId = ref<string | undefined>(undefined);

const scrollRef = ref<HTMLElement | null>(null);

async function scrollToBottom() {
  await nextTick();
  if (scrollRef.value) {
    scrollRef.value.scrollTop = scrollRef.value.scrollHeight;
  }
}

async function send() {
  const text = input.value.trim();
  if (!text || sending.value) return;
  input.value = '';
  messages.value.push({ role: 'user', content: text });
  messages.value.push({ role: 'assistant', content: '' });
  sending.value = true;
  await scrollToBottom();

  try {
    await streamChat(text, conversationId.value, (delta) => {
      const last = messages.value[messages.value.length - 1];
      last.content += delta;
      scrollToBottom();
    });
  } catch (e: any) {
    const last = messages.value[messages.value.length - 1];
    last.content = `（错误：${e?.message ?? '请求失败'}）`;
  } finally {
    sending.value = false;
  }
}

function logout() {
  userStore.logout();
  router.push('/login');
}

onMounted(() => {
  userStore.restoreUser();
});
</script>

<template>
  <div class="flex h-full flex-col bg-white">
    <header class="flex items-center justify-between border-b px-6 py-3">
      <div class="flex items-center gap-4">
        <h1 class="text-lg font-semibold text-gray-800">对话</h1>
        <el-button size="small" @click="router.push('/documents')">文档管理</el-button>
      </div>
      <div class="flex items-center gap-4">
        <span class="text-sm text-gray-500">{{ userStore.username }}</span>
        <el-button size="small" @click="logout">退出</el-button>
      </div>
    </header>

    <div ref="scrollRef" class="flex-1 space-y-4 overflow-y-auto p-6">
      <div v-if="messages.length === 0" class="py-10 text-center text-gray-400">
        开始和智能助手对话吧
      </div>
      <div
        v-for="(m, i) in messages"
        :key="i"
        class="flex"
        :class="m.role === 'user' ? 'justify-end' : 'justify-start'"
      >
        <div
          class="max-w-[70%] whitespace-pre-wrap rounded-lg px-4 py-2 text-sm"
          :class="
            m.role === 'user'
              ? 'bg-blue-500 text-white'
              : 'bg-gray-100 text-gray-800'
          "
        >
          {{ m.content }}
        </div>
      </div>
    </div>

    <footer class="border-t p-4">
      <div class="flex gap-2">
        <el-input
          v-model="input"
          placeholder="输入消息，回车发送"
          :disabled="sending"
          @keyup.enter="send"
        />
        <el-button type="primary" :loading="sending" @click="send">发送</el-button>
      </div>
    </footer>
  </div>
</template>
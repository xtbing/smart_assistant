<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { streamChat, resumeChat } from '../api/chat';
import { useUserStore } from '../stores/user';

const router = useRouter();
const userStore = useUserStore();

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  outline?: string; // 写作大纲确认点
}

// 会话 ID：保证同一会话内流式与 resume 映射到同一 thread
const conversationId = ref<string>(`conv-${Date.now()}`);

const messages = ref<ChatMessage[]>([]);
const input = ref('');
const sending = ref(false);
const waitingConfirm = ref(false); // 是否停在大纲确认点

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
  waitingConfirm.value = false;
  sending.value = true;
  await scrollToBottom();

  try {
    const result = await streamChat(
      text,
      conversationId.value,
      (delta) => {
        const last = messages.value[messages.value.length - 1];
        last.content += delta;
        scrollToBottom();
      },
      (outline) => {
        // 大纲确认点：把大纲展示在最后一条 assistant 消息
        const last = messages.value[messages.value.length - 1];
        last.outline = outline;
        waitingConfirm.value = true;
      }
    );
    // 若流式返回时停在 interrupt（且大纲已展示），保持 waitingConfirm
    if (result.interrupted && !waitingConfirm.value) {
      const last = messages.value[messages.value.length - 1];
      last.outline = result.outline;
      waitingConfirm.value = true;
    }
  } catch (e: any) {
    const last = messages.value[messages.value.length - 1];
    last.content = `（错误：${e?.message ?? '请求失败'}）`;
  } finally {
    sending.value = false;
  }
}

async function confirmOutline() {
  if (!waitingConfirm.value) return;
  waitingConfirm.value = false;
  sending.value = true;
  try {
    const last = messages.value[messages.value.length - 1];
    last.content = '正在根据确认的大纲撰写正文...';
    const res = await resumeChat(
      conversationId.value,
      '确认，继续',
      conversationId.value
    );
    // 成稿替换该消息（去掉大纲确认 UI，显示成文）
    if (res.answer && res.answer.length > 0) {
      last.content = res.answer;
      delete last.outline;
    }
    if (res.interrupted) {
      // 再次停在确认点
      waitingConfirm.value = true;
    }
    scrollToBottom();
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? '确认失败');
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
        class="flex flex-col"
        :class="m.role === 'user' ? 'items-end' : 'items-start'"
      >
        <div
          class="max-w-[75%] whitespace-pre-wrap rounded-lg px-4 py-2 text-sm"
          :class="
            m.role === 'user'
              ? 'bg-blue-500 text-white'
              : 'bg-gray-100 text-gray-800'
          "
        >
          {{ m.content || (m.outline ? '（生成大纲中）' : '...') }}
        </div>
        <!-- 写作大纲确认 UI -->
        <div
          v-if="m.outline && waitingConfirm && i === messages.length - 1"
          class="mt-2 w-[75%] rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm"
        >
          <p class="mb-2 font-medium text-amber-800">写作大纲已生成，请确认：</p>
          <pre class="whitespace-pre-wrap text-xs text-gray-700">{{ m.outline }}</pre>
          <div class="mt-3 flex gap-2">
            <el-button type="primary" size="small" :disabled="sending" @click="confirmOutline">
              确认并撰写正文
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <footer class="border-t p-4">
      <div class="flex gap-2">
        <el-input
          v-model="input"
          placeholder="输入消息，回车发送"
          :disabled="sending || waitingConfirm"
          @keyup.enter="send"
        />
        <el-button type="primary" :loading="sending" @click="send">发送</el-button>
      </div>
      <p v-if="waitingConfirm" class="mt-2 text-xs text-amber-600">
        请在上方确认写作大纲（确认后将开始撰写正文）。
      </p>
    </footer>
  </div>
</template>
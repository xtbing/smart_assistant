<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { streamChat, resumeChat } from '../api/chat';
import {
  listConversations,
  createConversation,
  deleteConversation,
  getConversationMessages,
  type ConversationInfo,
} from '../api/conversations';
import { useUserStore } from '../stores/user';

const router = useRouter();
const userStore = useUserStore();

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  outline?: string;
}

const conversations = ref<ConversationInfo[]>([]);
const currentConversationId = ref<string>('');
const messages = ref<ChatMessage[]>([]);
const input = ref('');
const sending = ref(false);
const waitingConfirm = ref(false);
const scrollRef = ref<HTMLElement | null>(null);

async function scrollToBottom() {
  await nextTick();
  if (scrollRef.value) {
    scrollRef.value.scrollTop = scrollRef.value.scrollHeight;
  }
}

async function loadConversations() {
  try {
    conversations.value = await listConversations();
  } catch {
    conversations.value = [];
  }
}

async function newConversation() {
  if (sending.value) return;
  try {
    const c = await createConversation();
    conversations.value.unshift(c);
    currentConversationId.value = c.conversation_id;
    messages.value = [];
    waitingConfirm.value = false;
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? '新建会话失败');
  }
}

async function switchConversation(c: ConversationInfo) {
  if (sending.value || currentConversationId.value === c.conversation_id) return;
  currentConversationId.value = c.conversation_id;
  messages.value = [];
  waitingConfirm.value = false;
  try {
    const hist = await getConversationMessages(c.conversation_id);
    messages.value = hist.map((m) => ({ role: m.role, content: m.content }));
    await scrollToBottom();
  } catch {
    // 历史加载失败则留空
  }
}

async function removeConversation(c: ConversationInfo) {
  try {
    await ElMessageBox.confirm(`确定删除会话「${c.title}」？`, '提示', { type: 'warning' });
  } catch {
    return;
  }
  try {
    await deleteConversation(c.conversation_id);
    conversations.value = conversations.value.filter(
      (x) => x.conversation_id !== c.conversation_id
    );
    if (currentConversationId.value === c.conversation_id) {
      currentConversationId.value = '';
      messages.value = [];
      if (conversations.value.length > 0) {
        await switchConversation(conversations.value[0]);
      }
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? '删除失败');
  }
}

async function send() {
  const text = input.value.trim();
  if (!text || sending.value || waitingConfirm.value) return;
  // 若当前无会话，先建一个
  if (!currentConversationId.value) {
    await newConversation();
    if (!currentConversationId.value) return;
  }
  input.value = '';
  messages.value.push({ role: 'user', content: text });
  messages.value.push({ role: 'assistant', content: '' });
  waitingConfirm.value = false;
  sending.value = true;
  await scrollToBottom();

  try {
    const result = await streamChat(
      text,
      currentConversationId.value,
      (delta) => {
        const last = messages.value[messages.value.length - 1];
        last.content += delta;
        scrollToBottom();
      },
      (outline) => {
        const last = messages.value[messages.value.length - 1];
        last.outline = outline;
        waitingConfirm.value = true;
      }
    );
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
    loadConversations();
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
      currentConversationId.value,
      '确认，继续',
      currentConversationId.value
    );
    if (res.answer && res.answer.length > 0) {
      last.content = res.answer;
      delete last.outline;
    }
    if (res.interrupted) {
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

onMounted(async () => {
  userStore.restoreUser();
  await loadConversations();
  if (conversations.value.length > 0) {
    await switchConversation(conversations.value[0]);
  }
});
</script>

<template>
  <div class="flex h-full bg-white">
    <!-- 会话侧边栏 -->
    <aside class="flex w-60 flex-col border-r bg-gray-50">
      <div class="p-3">
        <el-button type="primary" class="w-full" :disabled="sending" @click="newConversation">
          + 新建对话
        </el-button>
      </div>
      <div class="flex-1 overflow-y-auto px-2">
        <div
          v-for="c in conversations"
          :key="c.conversation_id"
          class="group mb-1 flex cursor-pointer items-center justify-between rounded px-2 py-2 text-sm"
          :class="
            c.conversation_id === currentConversationId
              ? 'bg-blue-100 text-blue-700'
              : 'hover:bg-gray-100 text-gray-700'
          "
          @click="switchConversation(c)"
        >
          <span class="flex-1 truncate">{{ c.title }}</span>
          <el-button
            link
            size="small"
            class="opacity-0 group-hover:opacity-100"
            @click.stop="removeConversation(c)"
          >
            删
          </el-button>
        </div>
        <div v-if="conversations.length === 0" class="py-6 text-center text-xs text-gray-400">
          暂无会话
        </div>
      </div>
    </aside>

    <!-- 聊天主区 -->
    <div class="flex flex-1 flex-col">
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
            :class="m.role === 'user' ? 'bg-blue-500 text-white' : 'bg-gray-100 text-gray-800'"
          >
            {{ m.content || (m.outline ? '（生成大纲中）' : '...') }}
          </div>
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
  </div>
</template>
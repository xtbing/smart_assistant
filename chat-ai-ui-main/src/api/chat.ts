import { api } from './user';

export interface ChatResult {
  thread_id: string;
  answer: string;
}

// 非流式对话
export async function sendChat(
  message: string,
  conversationId?: string
): Promise<ChatResult> {
  const res = await api.post<ChatResult>('/api/chat', {
    message,
    conversation_id: conversationId ?? null,
  });
  return res.data;
}

// 流式对话：通过 fetch + ReadableStream 解析 SSE
// 回调 onDelta 逐段接收 AI 增量；返回 Promise<{thread_id}>
export function streamChat(
  message: string,
  conversationId: string | undefined,
  onDelta: (delta: string) => void
): Promise<{ thread_id: string }> {
  const token = localStorage.getItem('access_token');

  return fetch('/api/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: token ? `Bearer ${token}` : '',
    },
    body: JSON.stringify({
      message,
      conversation_id: conversationId ?? null,
    }),
  })
    .then((resp) => {
      if (!resp.ok || !resp.body) {
        throw new Error(`stream failed: ${resp.status}`);
      }
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let threadId = '';

      function processLine(line: string) {
        if (!line.startsWith('data: ')) return;
        const payload = JSON.parse(line.slice(6));
        if (payload.type === 'thread_id') {
          threadId = payload.thread_id;
        } else if (payload.type === 'delta') {
          onDelta(payload.content);
        } else if (payload.type === 'error') {
          throw new Error(payload.error || 'unknown error');
        }
      }

      function read(): Promise<{ thread_id: string }> {
        return reader.read().then(({ done, value }) => {
          if (done) {
            if (buffer.trim()) processLine(buffer);
            return { thread_id: threadId };
          }
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() ?? '';
          lines.forEach(processLine);
          return read();
        });
      }

      return read();
    });
}
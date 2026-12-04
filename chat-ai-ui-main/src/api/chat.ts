import { api } from './user';

export interface ChatResult {
  thread_id: string;
  answer: string;
  interrupted?: boolean;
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

// 恢复 interrupt（写作大纲确认）
export async function resumeChat(
  threadId: string,
  feedback: string,
  conversationId?: string
): Promise<ChatResult> {
  const res = await api.post<ChatResult>(
    '/api/chat/resume',
    {
      message: feedback,
      conversation_id: conversationId ?? null,
      // 用同 thread 恢复
      thread_id: threadId,
    },
    { timeout: 600000 }
  );
  return res.data;
}

// 流式对话：通过 fetch + ReadableStream 解析 SSE
// onDelta 逐段接收回答；onInterrupt 在大纲确认点触发；
// 返回 Promise<{ thread_id, interrupted, outline }>
export function streamChat(
  message: string,
  conversationId: string | undefined,
  onDelta: (delta: string) => void,
  onInterrupt: (outline: string) => void
): Promise<{ thread_id: string; interrupted: boolean; outline: string }> {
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
      let interrupted = false;
      let outline = '';

      function processLine(line: string) {
        if (!line.startsWith('data: ')) return;
        const payload = JSON.parse(line.slice(6));
        if (payload.type === 'thread_id') {
          threadId = payload.thread_id;
        } else if (payload.type === 'delta') {
          onDelta(payload.content);
        } else if (payload.type === 'interrupt') {
          interrupted = true;
          outline = payload.outline ?? '';
          onInterrupt(outline);
        } else if (payload.type === 'error') {
          throw new Error(payload.error || 'unknown error');
        }
      }

      function read(): Promise<{
        thread_id: string;
        interrupted: boolean;
        outline: string;
      }> {
        return reader.read().then(({ done, value }) => {
          if (done) {
            if (buffer.trim()) processLine(buffer);
            return { thread_id: threadId, interrupted, outline };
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
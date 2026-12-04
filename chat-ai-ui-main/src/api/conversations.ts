import { api } from './user';

export interface ConversationInfo {
  conversation_id: string;
  title: string;
  updated_at: string;
}

export interface ChatHistoryMessage {
  role: 'user' | 'assistant';
  content: string;
}

export async function listConversations(): Promise<ConversationInfo[]> {
  const res = await api.get<{ conversations: ConversationInfo[] }>('/api/conversations');
  return res.data.conversations;
}

export async function createConversation(title = '新对话'): Promise<ConversationInfo> {
  const res = await api.post<ConversationInfo>('/api/conversations', { title });
  return res.data;
}

export async function renameConversation(conversationId: string, title: string): Promise<void> {
  await api.patch(`/api/conversations/${conversationId}`, { title });
}

export async function deleteConversation(conversationId: string): Promise<void> {
  await api.delete(`/api/conversations/${conversationId}`);
}

export async function getConversationMessages(
  conversationId: string
): Promise<ChatHistoryMessage[]> {
  const res = await api.get<{ messages: ChatHistoryMessage[] }>(
    `/api/conversations/${conversationId}/messages`
  );
  return res.data.messages;
}
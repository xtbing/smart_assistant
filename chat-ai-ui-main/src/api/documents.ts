import { api } from './user';

export interface DocumentInfo {
  doc_id: string;
  filename: string;
  file_path: string;
  size: number;
}

export interface UploadResult {
  status: string;
  message: string;
  processed_files: string[];
}

// 上传文档
export async function uploadDocuments(files: File[]): Promise<UploadResult> {
  const form = new FormData();
  files.forEach((f) => form.append('files', f));
  const res = await api.post<UploadResult>('/api/docs/upload', form);
  return res.data;
}

// 文档列表
export async function listDocuments(): Promise<DocumentInfo[]> {
  const res = await api.get<{ documents: DocumentInfo[] }>('/api/docs/documents');
  return res.data.documents;
}

// 删除文档
export async function deleteDocument(docId: string): Promise<void> {
  await api.delete(`/api/docs/documents/${docId}`);
}

// 重置系统
export async function resetSystem(): Promise<void> {
  await api.post('/api/docs/reset');
}
<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import {
  deleteDocument,
  listDocuments,
  resetSystem,
  uploadDocuments,
  type DocumentInfo,
} from '../api/documents';

const router = useRouter();

const documents = ref<DocumentInfo[]>([]);
const uploading = ref(false);
const uploadFileList = ref<any[]>([]);

async function load() {
  documents.value = await listDocuments();
}

async function handleUpload() {
  const files = uploadFileList.value
    .map((item: any) => item.raw)
    .filter(Boolean) as File[];
  if (files.length === 0) {
    ElMessage.warning('请选择要上传的文件');
    return;
  }
  uploading.value = true;
  try {
    const res = await uploadDocuments(files);
    if (res.status === 'success') {
      ElMessage.success(res.message);
      uploadFileList.value = [];
      await load();
    } else {
      ElMessage.error(res.message);
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? '上传失败');
  } finally {
    uploading.value = false;
  }
}

async function handleDelete(doc: DocumentInfo) {
  try {
    await ElMessageBox.confirm(`确定删除文档「${doc.filename}」？`, '提示', { type: 'warning' });
  } catch {
    return;
  }
  try {
    await deleteDocument(doc.doc_id);
    ElMessage.success('删除成功');
    await load();
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? '删除失败');
  }
}

async function handleReset() {
  try {
    await ElMessageBox.confirm('确定重置整个知识库？所有文档将被清空。', '警告', { type: 'error' });
  } catch {
    return;
  }
  try {
    await resetSystem();
    ElMessage.success('知识库已重置');
    await load();
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail ?? '重置失败');
  }
}

onMounted(load);
</script>

<template>
  <div class="flex h-full flex-col bg-white">
    <header class="flex items-center justify-between border-b px-6 py-3">
      <div class="flex items-center gap-4">
        <h1 class="text-lg font-semibold text-gray-800">文档管理</h1>
        <el-button size="small" @click="router.push('/chat')">对话</el-button>
      </div>
      <el-button type="danger" plain size="small" @click="handleReset">重置知识库</el-button>
    </header>

    <div class="flex items-center gap-3 border-b px-6 py-4">
      <el-upload
        v-model:file-list="uploadFileList"
        multiple
        :auto-upload="false"
      >
        <el-button type="primary">选择文件</el-button>
      </el-upload>
      <span class="text-sm text-gray-500">支持 PDF / TXT / MD</span>
      <el-button type="success" :loading="uploading" @click="handleUpload">上传</el-button>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <el-table :data="documents" border stripe>
        <el-table-column prop="filename" label="文件名" min-width="200" />
        <el-table-column label="大小" width="120">
          <template #default="{ row }">
            {{ (row.size / 1024).toFixed(1) }} KB
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="documents.length === 0" class="py-10 text-center text-gray-400">
        暂无文档，请上传文件
      </div>
    </div>
  </div>
</template>
import axios from 'axios';

export interface HealthStatus {
  status: string;
  service: string;
}

// 阶段0：探活 main_service。
export async function fetchHealth(): Promise<HealthStatus> {
  const res = await axios.get<HealthStatus>('/api/health');
  return res.data;
}
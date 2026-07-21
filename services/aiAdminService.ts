import { apiClient } from "./apiClient.ts";
import type { AICandidate, AIConfigStatus, AIConnectionResult, GenerateCandidatesInput, GenerateCandidatesResult } from "@/types/ai-admin";

interface AdminApiClient {
  get<T>(path: string): Promise<T>;
  post<T>(path: string, data?: unknown): Promise<T>;
  put<T>(path: string, data: unknown): Promise<T>;
  delete<T>(path: string): Promise<T>;
}

export function createAIAdminService(client: AdminApiClient = apiClient) {
  return {
    getConfig: () => client.get<AIConfigStatus>("/api/v1/ai/config"),
    updateConfig: (data: Partial<Pick<AIConfigStatus, "aiEnabled" | "provider" | "model" | "networkEnabled">>) => client.put<AIConfigStatus>("/api/v1/ai/config", data),
    saveCredential: (apiKey: string) => client.put<{ hasCredential: boolean }>("/api/v1/ai/credentials/deepseek", { apiKey }),
    deleteCredential: () => client.delete<{ hasCredential: boolean }>("/api/v1/ai/credentials/deepseek"),
    testConnection: () => client.post<AIConnectionResult>("/api/v1/ai/config/test"),
    generateCandidates: (data: GenerateCandidatesInput) => client.post<GenerateCandidatesResult>("/api/v1/ai/generation/candidates", data),
    listCandidates: () => client.get<{ items: AICandidate[]; total: number }>("/api/v1/ai/candidates"),
    approve: (id: string) => client.post<AICandidate>(`/api/v1/ai/candidates/${id}/approve`, { reviewerId: "local-self-use", comment: "本机自用审核通过" }),
    reject: (id: string) => client.post<AICandidate>(`/api/v1/ai/candidates/${id}/reject`, { reviewerId: "local-self-use", comment: "本机自用审核拒绝" }),
    publish: (id: string) => client.post(`/api/v1/ai/candidates/${id}/publish`),
  };
}

export const aiAdminService = createAIAdminService();

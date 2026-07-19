import { apiClient } from "./apiClient";
import type { ApiErrorBookItem, ApiKnowledgePoint, ApiLearningOverview, ApiMasteryItem, ApiStudent } from "@/types/api";

export const studentApi = {
  current: () => apiClient.get<ApiStudent>("/api/v1/students/current"),
  updateCurrent: (data: Partial<Pick<ApiStudent,"nickname"|"grade"|"learningTarget"|"dailyQuestionGoal"|"avatar">>) =>
    apiClient.patch<ApiStudent>("/api/v1/students/current", data),
};
export const knowledgeApi = {
  list: (grade?: string) => apiClient.get<{items:ApiKnowledgePoint[];total:number}>(`/api/v1/knowledge-points${grade ? `?grade=${encodeURIComponent(grade)}` : ""}`),
};
export const learningDataApi = {
  errors: () => apiClient.get<{items:ApiErrorBookItem[];total:number}>("/api/v1/error-book"),
  mastery: () => apiClient.get<{items:ApiMasteryItem[];total:number}>("/api/v1/mastery"),
  overview: () => apiClient.get<ApiLearningOverview>("/api/v1/learning-data/overview"),
};

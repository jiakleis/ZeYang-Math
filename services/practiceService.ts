import type { ApiDifficulty, ApiPracticeAvailability, ApiPracticeDetail, ApiPracticeRecommendation, ApiPracticeResult, ApiQuestionType } from "@/types/api";
import { apiClient } from "./apiClient.ts";

export interface CreatePracticeInput { grade:string; knowledgePointId:string; difficulty:ApiDifficulty; questionCount:number; questionTypes:ApiQuestionType[] }
export const practiceService = {
  create: (request:CreatePracticeInput) => apiClient.post<ApiPracticeDetail>("/api/v1/practices", request),
  get: (id:string) => apiClient.get<ApiPracticeDetail>(`/api/v1/practices/${id}`),
  saveAnswer: (practiceId:string,questionId:string,studentAnswer:string,timeUsedSeconds=0) => apiClient.put(`/api/v1/practices/${practiceId}/answers/${questionId}`, {studentAnswer,timeUsedSeconds,markedForReview:false}),
  submit: (practiceId:string) => apiClient.post<{practiceId:string;status:string;gradedCount:number;pendingCount:number}>(`/api/v1/practices/${practiceId}/submit`),
  result: (practiceId:string) => apiClient.get<ApiPracticeResult>(`/api/v1/practices/${practiceId}/result`),
  availability: (input:{knowledgePointId:string;difficulty:ApiDifficulty;questionTypes:ApiQuestionType[];requestedCount:number}) => {
    const query=new URLSearchParams({knowledgePointId:input.knowledgePointId,difficulty:input.difficulty,requestedCount:String(input.requestedCount)});
    input.questionTypes.forEach(type=>query.append("questionTypes",type));
    return apiClient.get<ApiPracticeAvailability>(`/api/v1/practices/availability?${query}`);
  },
  recommendation: (grade:string) => apiClient.get<ApiPracticeRecommendation>(`/api/v1/practices/recommendation?grade=${encodeURIComponent(grade)}`),
};

import type { GradeAnswerRequest, GradeResult } from "@/types/answer";
import type { GenerateQuestionsRequest } from "@/types/practice";
import type { Question } from "@/types/question";
import type { ConnectionTestResult, DeepSeekConfig } from "@/types/settings";
import { mockQuestions } from "@/data/mock/questions";
import { isApiKeyConfigured } from "@/utils/settings";
export interface VariantQuestionRequest { questionId: string; count: number }
export interface AIService { generateQuestions(request: GenerateQuestionsRequest): Promise<Question[]>; gradeSubjectiveAnswer(request: GradeAnswerRequest): Promise<GradeResult>; generateVariantQuestions(request: VariantQuestionRequest): Promise<Question[]>; testConnection(config: DeepSeekConfig): Promise<ConnectionTestResult> }
export class MockAIService implements AIService {
 async generateQuestions(request: GenerateQuestionsRequest) { return mockQuestions.filter(q => q.grade === request.grade && q.topic === request.topic).slice(0, request.count); }
 async gradeSubjectiveAnswer() { return { score: 0, correct: false, feedback: "Phase 1.5 模拟批改结果" }; }
 async generateVariantQuestions(request: VariantQuestionRequest) { return mockQuestions.filter(q => q.id === request.questionId).slice(0, request.count); }
 async testConnection(config: DeepSeekConfig) { return isApiKeyConfigured(config.apiKey) ? { success:true, message:"模拟连接成功（未发送网络请求）" } : { success:false, message:"API Key 不能为空" }; }
}
export const aiService: AIService = new MockAIService();

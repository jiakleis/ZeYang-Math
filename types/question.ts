import type { Grade } from "./student";
export type QuestionType = "选择题" | "填空题" | "计算题" | "解答题";
export type Difficulty = "简单" | "中等" | "困难";
export interface QuestionOption { key:string;content:string }
export interface Question { id: string; generationBatchId?: string; grade: Grade; category: string; topic: string; knowledgePointId: string; knowledgePointName: string; questionType: QuestionType; difficulty: Difficulty; stem: string; options?: QuestionOption[]|string[]; standardAnswer: string; explanation?: string; scoringCriteria?: string[]; keySteps?: string[]; commonMistakes?: string[]; totalScore: number; sourceType?: "mock" | "ai" | "manual"; contentHash?: string; validationStatus?: "pending" | "valid" | "invalid"; createdAt: string }

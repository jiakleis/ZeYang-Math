import type { ApiDifficulty, ApiQuestionType } from "./api";

export interface AIConfigStatus {
  applicationMode: "student" | "self_use";
  aiEnabled: boolean;
  provider: string;
  model: string;
  networkEnabled: boolean;
  hasCredential: boolean;
  ready: boolean;
}

export interface AIConnectionResult { provider: string; model: string; latency: number }

export interface AICandidate {
  id: string;
  generationBatchId: string;
  knowledgePointId: string;
  questionType: ApiQuestionType;
  difficulty: ApiDifficulty;
  stem: string;
  options?: { key: string; content: string }[] | null;
  standardAnswer: string;
  explanation: string;
  qualityScore: number;
  validationStatus: string;
  candidateStatus: string;
  publishedQuestionId?: string | null;
  createdAt: string;
}

export interface GenerateCandidatesInput {
  knowledgePointId: string;
  knowledgePointName: string;
  difficulty: ApiDifficulty;
  questionTypes: ApiQuestionType[];
  count: number;
  promptVersion: "question-generation.v1";
}

export interface GenerateCandidatesResult {
  batchId: string;
  status: string;
  requestedCount: number;
  generatedCount: number;
  validCount: number;
  invalidCount: number;
}

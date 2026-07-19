import type { Difficulty, Question, QuestionType } from "./question";
import type { Grade } from "./student";
export type PracticeMode = "普通练习" | "限时练习" | "AI智能组卷";
export interface GenerateQuestionsRequest { grade: Grade; topic: string; questionTypes: QuestionType[]; difficulty: Difficulty; count: number; mode: PracticeMode }
export interface PracticeSession { id: string; questions: Question[]; startedAt: string; durationSeconds: number }

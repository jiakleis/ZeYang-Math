import type { Grade } from "./student";
export type MasteryLevel = "薄弱" | "一般" | "掌握" | "熟练";
export interface KnowledgePoint { id: string; category: string; name: string; grades: Grade[]; mastery: number; recentAccuracy: number; sessions: number; errorCount: number }

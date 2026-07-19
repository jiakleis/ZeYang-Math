export type ErrorStatus = "待复习" | "复习中" | "再次做错" | "已掌握";
export interface ErrorRecord { id: string; questionId: string; title: string; wrongAnswer: string; rightAnswer: string; reason: string; knowledgePointId: string; knowledgePointName: string; status: ErrorStatus; date: string; reviewCount: number }

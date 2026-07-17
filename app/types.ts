export type PageKey = "home" | "practice" | "quiz" | "result" | "weak" | "errors" | "data" | "settings";
export type Mastery = "薄弱" | "一般" | "掌握" | "熟练";
export type QuestionType = "选择题" | "填空题" | "计算题" | "解答题";
export interface Question { id: number; type: QuestionType; stem: string; options?: string[]; answer: string; knowledge: string; score: number; }
export interface Knowledge { category: string; name: string; mastery: number; recent: number; sessions: number; errors: number; }

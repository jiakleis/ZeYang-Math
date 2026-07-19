export interface Answer { questionId: string; content: string; marked: boolean }
export interface GradeAnswerRequest { questionId: string; answer: string }
export interface GradeResult { score: number; correct: boolean; feedback: string }

export type ApiQuestionType = "choice" | "fill" | "calculation" | "solution";
export type ApiDifficulty = "easy" | "medium" | "hard";

export interface ApiStudent {
  id: string; nickname: string; grade: "初一" | "初二" | "初三"; learningTarget?: string | null;
  dailyQuestionGoal: number; avatar?: string | null; streakDays: number; createdAt: string; updatedAt: string;
}
export interface ApiKnowledgePoint {
  id: string; code: string; name: string; grades: string[]; examCategory: string; category: string;
  supportedQuestionTypes: ApiQuestionType[]; status: string;
}
export interface ApiQuestion {
  id: string; gradeScope: string; category: string; topic: string; knowledgePointId: string; knowledgePointName: string;
  questionType: ApiQuestionType; difficulty: ApiDifficulty; stem: string; options?: {key:string;content:string}[] | null;
  standardAnswer: string; explanation: string; keySteps?:string[]; commonMistakes?:string[]; totalScore: number; createdAt: string;
}
export interface ApiPracticeDetail {
  practice: { id:string; title:string; requestedDifficulty:ApiDifficulty; requestedQuestionCount:number; durationSeconds?:number|null };
  questions: { sequence:number; question:ApiQuestion }[];
  availableCount?:number|null;
  adjustmentMessage?:string|null;
}
export interface ApiPracticeAvailability { availableCount:number;canStart:boolean;suggestedCount:number;message:string }
export interface ApiPracticeRecommendation { knowledgePointId:string;difficulty:ApiDifficulty;questionTypes:ApiQuestionType[];questionCount:number;availableCount:number }
export interface ApiPracticeResult {
  practiceId:string; score:number; totalScore:number; accuracy:number; correctCount:number; gradedCount:number; pendingCount:number;
  unansweredQuestionIds:string[]; errors:{questionId:string;knowledgePointId:string;studentAnswer?:string|null;standardAnswer:string}[];
}
export interface ApiErrorBookItem {
  id:string; questionId:string; title:string; studentAnswer?:string|null; standardAnswer:string; errorReason?:string|null;
  knowledgePointId:string; knowledgePointName:string; status:"pending"|"reviewing"|"mastered"|"ignored"; lastErrorAt:string; reviewCount:number;
  explanation:string; keySteps:string[]; commonMistakes:string[];
}
export interface ApiMasteryItem {
  id:string; knowledgePointId:string; knowledgePointName:string; category:string; score:number; practiceCount:number;
  answerCount:number; correctCount:number; wrongCount:number;
}
export interface ApiLearningOverview {
  totalAnswers:number; accuracy:number; learningSeconds:number; masteredCount:number; knowledgePointCount:number; recentAccuracies:number[];
  todayAnswers:number; weeklyAnswers:number; weeklyAccuracy:number; errorCount:number;
  recentPractices:{id:string;title:string;difficulty:ApiDifficulty;questionCount:number;accuracy:number;finishedAt:string}[];
}

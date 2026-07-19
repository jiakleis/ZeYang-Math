import type { Question } from "@/types/question";
export function isAnswered(answer?: string) { return Boolean(answer?.trim()); }
export function getAnsweredCount(questions: Question[], answers: Record<string,string>) { return questions.filter(q => isAnswered(answers[q.id])).length; }
export function getUnansweredCount(questions: Question[], answers: Record<string,string>) { return questions.length - getAnsweredCount(questions, answers); }
export function getRendererKind(type: Question["questionType"]) { return type === "选择题" ? "choice" : type === "填空题" ? "fill" : type === "计算题" ? "calculation" : "solution"; }

import type { GradeAnswerRequest } from "@/types/answer";
import { aiService } from "./aiService";
export const gradingService = { grade: (request: GradeAnswerRequest) => aiService.gradeSubjectiveAnswer(request) };

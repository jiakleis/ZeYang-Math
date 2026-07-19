import { filterKnowledgeByGrade } from "@/data/mock/topics";
export const masteryService = { listByGrade: async (grade: Parameters<typeof filterKnowledgeByGrade>[0]) => filterKnowledgeByGrade(grade) };

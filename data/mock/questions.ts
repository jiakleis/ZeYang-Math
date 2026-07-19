import type { Question } from "@/types/question";
const createdAt = "2026-07-17T12:00:00.000Z";
export const mockQuestions: Question[] = [
 { id:"q1", grade:"初三", category:"函数", topic:"二次函数图像与性质", knowledgePointId:"quadratic-function", knowledgePointName:"二次函数图像与性质", questionType:"选择题", difficulty:"中等", stem:"若二次函数 y = x² - 4x + 3，则图像的对称轴是（ ）", options:["x = -2","x = 2","x = -4","x = 4"], standardAnswer:"x = 2", totalScore:4, sourceType:"mock", validationStatus:"valid", createdAt },
 { id:"q2", grade:"初三", category:"方程与不等式", topic:"一元二次方程", knowledgePointId:"quadratic-equation", knowledgePointName:"一元二次方程", questionType:"填空题", difficulty:"中等", stem:"方程 x² - 5x + 6 = 0 的两根之和为 ____。", standardAnswer:"5", totalScore:4, sourceType:"mock", validationStatus:"valid", createdAt },
 { id:"q3", grade:"初三", category:"方程与不等式", topic:"一元二次方程", knowledgePointId:"quadratic-equation", knowledgePointName:"一元二次方程", questionType:"计算题", difficulty:"中等", stem:"解方程：(x - 1)(x + 3) = 5。请写出完整步骤。", standardAnswer:"x=2 或 x=-4", totalScore:6, sourceType:"mock", validationStatus:"valid", createdAt },
 { id:"q4", grade:"初三", category:"方程与不等式", topic:"一元二次方程", knowledgePointId:"quadratic-equation", knowledgePointName:"一元二次方程", questionType:"解答题", difficulty:"中等", stem:"某商品原价 200 元，连续两次以相同百分率降价后售价为 162 元，求每次降价率。", standardAnswer:"10%", totalScore:8, sourceType:"mock", validationStatus:"valid", createdAt },
];

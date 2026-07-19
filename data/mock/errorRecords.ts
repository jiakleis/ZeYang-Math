import type { ErrorRecord } from "@/types/error-book";
export const mockErrorRecords: ErrorRecord[] = [
 { id:"e1", questionId:"q1", title:"抛物线平移后顶点坐标判断", wrongAnswer:"(-2, 1)", rightAnswer:"(2, 1)", reason:"左右平移方向判断相反", knowledgePointId:"quadratic-function", knowledgePointName:"二次函数图像与性质", status:"待复习", date:"2026-07-16", reviewCount:0 },
 { id:"e2", questionId:"q2", title:"分式方程的增根检验", wrongAnswer:"x = 2", rightAnswer:"无解", reason:"求解后遗漏检验步骤", knowledgePointId:"fraction", knowledgePointName:"分式方程", status:"再次做错", date:"2026-07-14", reviewCount:2 },
];

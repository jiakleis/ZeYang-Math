import type { KnowledgePoint } from "@/types/knowledge";
import type { Grade } from "@/types/student";
export const mockKnowledgePoints: KnowledgePoint[] = [
  { id:"real", category:"数与式", name:"实数", grades:["初一","初二","初三","中考综合"], mastery:84, recentAccuracy:86, sessions:8, errorCount:2 },
  { id:"linear", category:"方程与不等式", name:"一元一次方程", grades:["初一","初二","初三","中考综合"], mastery:90, recentAccuracy:92, sessions:9, errorCount:1 },
  { id:"fraction", category:"方程与不等式", name:"分式方程", grades:["初二","初三","中考综合"], mastery:58, recentAccuracy:56, sessions:5, errorCount:6 },
  { id:"similar", category:"图形与几何", name:"相似三角形", grades:["初二","初三","中考综合"], mastery:72, recentAccuracy:75, sessions:6, errorCount:3 },
  { id:"quadratic-equation", category:"方程与不等式", name:"一元二次方程", grades:["初三","中考综合"], mastery:66, recentAccuracy:70, sessions:4, errorCount:4 },
  { id:"quadratic-function", category:"函数", name:"二次函数图像与性质", grades:["初三","中考综合"], mastery:48, recentAccuracy:45, sessions:4, errorCount:7 },
  { id:"circle", category:"图形与几何", name:"圆的切线", grades:["初三","中考综合"], mastery:55, recentAccuracy:52, sessions:3, errorCount:5 },
  { id:"probability", category:"统计与概率", name:"概率综合", grades:["中考综合"], mastery:94, recentAccuracy:96, sessions:7, errorCount:1 },
];
export function filterKnowledgeByGrade(grade: Grade) { return mockKnowledgePoints.filter(point => point.grades.includes(grade)); }

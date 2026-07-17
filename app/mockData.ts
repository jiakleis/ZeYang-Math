import type { Knowledge, Question } from "./types";

export const student = { name: "泽洋同学", grade: "初二", streak: 12 };
export const todayTasks = [
  { icon: "✦", title: "今日智能练习", detail: "10 题 · 预计 20 分钟", target: "practice" },
  { icon: "↻", title: "待复习错题", detail: "6 题等待巩固", target: "errors" },
  { icon: "◎", title: "薄弱专题训练", detail: "一元二次方程", target: "weak" },
] as const;
export const categories = {
  "数与式": ["实数", "整式与因式分解", "分式", "二次根式"],
  "方程与不等式": ["一元一次方程", "二元一次方程组", "分式方程", "一元二次方程", "一元一次不等式", "不等式组"],
  "函数": ["一次函数", "反比例函数", "二次函数"],
  "图形与几何": ["三角形", "全等三角形", "相似三角形", "四边形", "圆", "图形变换", "锐角三角函数"],
  "统计与概率": ["数据分析", "概率初步"],
};
export const knowledge: Knowledge[] = [
  { category: "函数", name: "二次函数图像与性质", mastery: 48, recent: 45, sessions: 4, errors: 7 },
  { category: "图形与几何", name: "圆的切线", mastery: 55, recent: 52, sessions: 3, errors: 5 },
  { category: "方程与不等式", name: "分式方程", mastery: 58, recent: 56, sessions: 5, errors: 6 },
  { category: "图形与几何", name: "相似三角形", mastery: 72, recent: 75, sessions: 6, errors: 3 },
  { category: "数与式", name: "二次根式", mastery: 84, recent: 86, sessions: 8, errors: 2 },
  { category: "统计与概率", name: "概率初步", mastery: 94, recent: 96, sessions: 7, errors: 1 },
];
export const questions: Question[] = [
  { id: 1, type: "选择题", stem: "若二次函数 y = x² - 4x + 3，则其图像的对称轴是（ ）", options: ["x = -2", "x = 2", "x = -4", "x = 4"], answer: "x = 2", knowledge: "二次函数图像与性质", score: 4 },
  { id: 2, type: "填空题", stem: "方程 x² - 5x + 6 = 0 的两个根之和为 ____。", answer: "5", knowledge: "一元二次方程", score: 4 },
  { id: 3, type: "计算题", stem: "解方程：(x - 1)(x + 3) = 5。请写出完整计算步骤。", answer: "x=-1±√9，即 x=2 或 x=-4", knowledge: "一元二次方程", score: 6 },
  { id: 4, type: "解答题", stem: "某商品原价 200 元，连续两次降价后售价为 162 元，且每次降价率相同。求每次降价的百分率。", answer: "设降价率为x，200(1-x)²=162，解得x=10%", knowledge: "一元二次方程的应用", score: 8 },
  { id: 5, type: "选择题", stem: "抛物线 y = (x-1)² + 2 的顶点坐标是（ ）", options: ["(1,2)", "(-1,2)", "(1,-2)", "(-1,-2)"], answer: "(1,2)", knowledge: "二次函数图像变换", score: 4 },
];
export const records = [
  ["一元二次方程", "中等", "10题", "80%", "今天 19:42"], ["相似三角形", "中等", "15题", "87%", "昨天 20:18"], ["二次根式", "简单", "10题", "90%", "7月15日"],
];
export const errorItems = [
  { id: 1, title: "抛物线平移后顶点坐标判断", wrong: "(-2, 1)", right: "(2, 1)", reason: "左右平移方向判断相反", knowledge: "二次函数图像变换", status: "待复习", date: "2026-07-16", count: 0 },
  { id: 2, title: "分式方程的增根检验", wrong: "x = 2", right: "无解", reason: "求解后遗漏检验步骤", knowledge: "分式方程", status: "再次做错", date: "2026-07-14", count: 2 },
  { id: 3, title: "圆的切线性质综合应用", wrong: "∠A=45°", right: "∠A=30°", reason: "未使用半径垂直切线", knowledge: "圆的切线", status: "复习中", date: "2026-07-12", count: 1 },
];
export const trend = [62, 68, 71, 69, 76, 82, 80];

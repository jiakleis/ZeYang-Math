import type { Grade } from "./student";
export interface DeepSeekConfig { apiKey: string; baseUrl: string; model: string }
export interface StudentSettings { name: string; grade: Grade }
export interface PracticePreferences { defaultCount: number; defaultDifficulty: "简单" | "中等" | "困难" }
export interface AppSettings { deepSeek: DeepSeekConfig; student: StudentSettings; preferences: PracticePreferences }
export interface ConnectionTestResult { success: boolean; message: string }

import type { AppSettings } from "@/types/settings";
const KEY = "zeyang-settings";
export const defaultSettings: AppSettings = { deepSeek:{ apiKey:"", baseUrl:"https://api.deepseek.com", model:"deepseek-chat" }, student:{ name:"泽洋同学", grade:"初二" }, preferences:{ defaultCount:10, defaultDifficulty:"中等" } };
export const settingsService = {
 load(): AppSettings { if (typeof sessionStorage === "undefined") return defaultSettings; const value=sessionStorage.getItem(KEY); return value ? JSON.parse(value) : defaultSettings; },
 save(settings: AppSettings) { sessionStorage.setItem(KEY, JSON.stringify(settings)); }
};

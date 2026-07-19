import type { MasteryLevel } from "@/types/knowledge";
export function getMasteryLevel(value: number): MasteryLevel { if (value < 60) return "薄弱"; if (value < 80) return "一般"; if (value < 90) return "掌握"; return "熟练"; }

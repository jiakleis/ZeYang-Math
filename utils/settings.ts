export const CLEAR_CONFIRM_TEXT = "确认清空";
export function canClearData(value: string) { return value === CLEAR_CONFIRM_TEXT; }
export function isApiKeyConfigured(value: string) { return value.trim().length > 0; }

import assert from "node:assert/strict";
import test from "node:test";
import { readFile } from "node:fs/promises";
import { createAIAdminService } from "../services/aiAdminService.ts";

test("AI管理service调用既有生成和Candidate审核接口", async () => {
  const calls: { method: string; path: string; data?: unknown }[] = [];
  const client = {
    get: async <T>(path: string) => { calls.push({ method: "GET", path }); return { items: [], total: 0 } as T; },
    post: async <T>(path: string, data?: unknown) => { calls.push({ method: "POST", path, data }); return {} as T; },
    put: async <T>(path: string, data: unknown) => { calls.push({ method: "PUT", path, data }); return { hasCredential: true } as T; },
    delete: async <T>(path: string) => { calls.push({ method: "DELETE", path }); return { hasCredential: false } as T; },
  };
  const service = createAIAdminService(client);
  await service.generateCandidates({ knowledgePointId: "kp1", knowledgePointName: "一元一次方程", difficulty: "medium", questionTypes: ["choice"], count: 1, promptVersion: "question-generation.v1" });
  await service.approve("candidate-1");
  await service.reject("candidate-2");
  await service.publish("candidate-3");
  assert.deepEqual(calls.map(({ method, path }) => `${method} ${path}`), [
    "POST /api/v1/ai/generation/candidates",
    "POST /api/v1/ai/candidates/candidate-1/approve",
    "POST /api/v1/ai/candidates/candidate-2/reject",
    "POST /api/v1/ai/candidates/candidate-3/publish",
  ]);
});

test("学生模式入口由self_use状态严格控制", async () => {
  const learningApp = await readFile(new URL("../app/LearningApp.tsx", import.meta.url), "utf8");
  const sidebar = await readFile(new URL("../components/layout/Sidebar.tsx", import.meta.url), "utf8");
  assert.match(learningApp, /applicationMode==="self_use"/);
  assert.match(sidebar, /showAIAdmin\?\[\.\.\.nav/);
});

test("Key输入使用密码框且不进入浏览器持久存储", async () => {
  const page = await readFile(new URL("../components/ai-admin/AIAdminPage.tsx", import.meta.url), "utf8");
  assert.match(page, /type="password"/);
  assert.match(page, /autoComplete="new-password"/);
  assert.match(page, /setKeyInput\(""\)/);
  assert.doesNotMatch(page, /localStorage|sessionStorage/);
  assert.doesNotMatch(page, /get_secret|credential\.value/);
});

"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/common/Button";
import { EmptyState } from "@/components/common/EmptyState";
import { aiAdminService } from "@/services/aiAdminService";
import { knowledgeApi } from "@/services/learningApi";
import type { AICandidate, AIConfigStatus } from "@/types/ai-admin";
import type { ApiDifficulty, ApiKnowledgePoint, ApiQuestionType } from "@/types/api";

const difficultyLabels: Record<ApiDifficulty, string> = { easy: "简单", medium: "中等", hard: "困难" };
const typeLabels: Record<ApiQuestionType, string> = { choice: "选择题", fill: "填空题", calculation: "计算题", solution: "解答题" };

export function AIAdminPage({ notify }: { notify: (message: string) => void }) {
  const [config, setConfig] = useState<AIConfigStatus | null>(null);
  const [provider, setProvider] = useState<"fake" | "deepseek">("fake");
  const [model, setModel] = useState("fake-question-model");
  const [keyInput, setKeyInput] = useState("");
  const [knowledgePoints, setKnowledgePoints] = useState<ApiKnowledgePoint[]>([]);
  const [knowledgePointId, setKnowledgePointId] = useState("");
  const [difficulty, setDifficulty] = useState<ApiDifficulty>("medium");
  const [questionType, setQuestionType] = useState<ApiQuestionType>("choice");
  const [count, setCount] = useState(1);
  const [candidates, setCandidates] = useState<AICandidate[]>([]);
  const [busy, setBusy] = useState(false);

  const refreshCandidates = useCallback(async () => {
    const result = await aiAdminService.listCandidates();
    setCandidates(result.items);
  }, []);

  useEffect(() => {
    Promise.all([aiAdminService.getConfig(), knowledgeApi.list()])
      .then(([status, knowledge]) => {
        setConfig(status);
        setProvider(status.provider === "deepseek" ? "deepseek" : "fake");
        setModel(status.model);
        setKnowledgePoints(knowledge.items);
        setKnowledgePointId(knowledge.items[0]?.id ?? "");
        if (status.applicationMode === "self_use") return refreshCandidates();
      })
      .catch((error) => notify(error instanceof Error ? error.message : "AI管理信息加载失败"));
  }, [notify, refreshCandidates]);

  const run = async (action: () => Promise<unknown>, success: string) => {
    setBusy(true);
    try { await action(); notify(success); }
    catch (error) { notify(error instanceof Error ? error.message : "操作失败，请稍后重试"); }
    finally { setBusy(false); }
  };

  if (!config) return <div className="card generate"><div className="spinner">AI</div><h2>正在加载AI管理设置</h2></div>;
  if (config.applicationMode !== "self_use") return <EmptyState title="当前模式不提供AI管理" description="学生学习功能可以正常使用。" />;

  const selectedKnowledge = knowledgePoints.find((item) => item.id === knowledgePointId);
  const saveKey = () => run(async () => {
    try {
      const result = await aiAdminService.saveCredential(keyInput);
      setConfig((current) => current && ({ ...current, hasCredential: result.hasCredential, ready: current.aiEnabled && current.networkEnabled && result.hasCredential }));
    } finally { setKeyInput(""); }
  }, "AI凭据已安全保存");
  const deleteKey = () => run(async () => {
    const result = await aiAdminService.deleteCredential();
    setConfig((current) => current && ({ ...current, hasCredential: result.hasCredential, ready: false }));
    setKeyInput("");
  }, "AI凭据已删除");
  const testConnection = () => run(async () => {
    const result = await aiAdminService.testConnection();
    notify(`连接成功，耗时 ${result.latency}ms`);
  }, "连接测试完成");
  const generate = () => run(async () => {
    if (!selectedKnowledge) throw new Error("请选择知识点");
    await aiAdminService.generateCandidates({ knowledgePointId: selectedKnowledge.id, knowledgePointName: selectedKnowledge.name, difficulty, questionTypes: [questionType], count, promptVersion: "question-generation.v1" });
    await refreshCandidates();
  }, "候选题生成完成");
  const candidateAction = (action: () => Promise<unknown>, message: string) => run(async () => { await action(); await refreshCandidates(); }, message);

  const toggleConfig = (field: "aiEnabled" | "networkEnabled") => run(async () => {
    const next = !config[field];
    const updated = await aiAdminService.updateConfig({ [field]: next });
    setConfig(updated);
  }, `${field === "aiEnabled" ? "AI功能" : "网络访问"}已${config[field] ? "关闭" : "开启"}`);

  const saveProviderConfig = () => run(async () => {
    const updated = await aiAdminService.updateConfig({ provider, model });
    setConfig(updated);
  }, `Provider已切换为${provider === "deepseek" ? "DeepSeek" : "Fake"}`);

  return <div className="ai-admin-grid">
    <section className="card setting-section">
      <div className="setting-head"><div className="setting-icon">AI</div><div><h2>AI增强设置</h2><p>仅用于本机自用题库管理</p></div></div>
      <div className="ai-status-grid">
        <span>AI模式<b>自用模式</b></span><span>Provider<b>{config.provider}</b></span><span>模型<b>{config.model}</b></span><span>Key状态<b>{config.hasCredential ? "已配置" : "未配置"}</b></span><span>就绪状态<b>{config.ready ? "就绪" : "未就绪"}</b></span>
      </div>
      <label>Provider</label>
      <select value={provider} disabled={busy} onChange={(event) => {
        setProvider(event.target.value as "fake" | "deepseek");
        if (event.target.value === "deepseek") {
          setModel("deepseek-chat");
        } else {
          setModel("fake-question-model");
        }
      }}>
        <option value="fake">Fake (测试模式)</option>
        <option value="deepseek">DeepSeek (真实AI)</option>
      </select>
      <label>Model</label>
      <input type="text" value={model} disabled={busy} onChange={(event) => setModel(event.target.value)} placeholder="输入模型名称" />
      <Button disabled={busy || config.provider === provider && config.model === model} onClick={saveProviderConfig}>保存Provider配置</Button>
      <label className="switch-line">
        <span>AI功能<b>{config.aiEnabled ? "已开启" : "已关闭"}</b><small>启用后可使用AI生成候选题</small></span>
        <input type="checkbox" checked={config.aiEnabled} disabled={busy} onChange={() => toggleConfig("aiEnabled")} />
      </label>
      <label className="switch-line">
        <span>网络访问<b>{config.networkEnabled ? "已开启" : "已关闭"}</b><small>启用后连接DeepSeek API</small></span>
        <input type="checkbox" checked={config.networkEnabled} disabled={busy} onChange={() => toggleConfig("networkEnabled")} />
      </label>
      <label htmlFor="deepseek-key">DeepSeek Key</label>
      <input id="deepseek-key" type="password" autoComplete="new-password" value={keyInput} onChange={(event) => setKeyInput(event.target.value)} placeholder="输入后安全保存，不会在页面回显" />
      <div className="admin-actions"><Button disabled={busy || !keyInput.trim()} onClick={saveKey}>保存Key</Button><Button kind="danger" disabled={busy || !config.hasCredential} onClick={deleteKey}>删除Key</Button><Button kind="ghost" disabled={busy || !config.hasCredential || !config.networkEnabled} onClick={testConnection}>测试连接</Button></div>
      <div className="safe-box">凭据由Windows安全存储管理，页面不会读取或显示已保存的内容。</div>
    </section>

    <section className="card setting-section">
      <div className="setting-head"><div className="setting-icon">＋</div><div><h2>扩充候选题库</h2><p>生成后仍需审核和发布</p></div></div>
      <label>知识点</label><select value={knowledgePointId} onChange={(event) => setKnowledgePointId(event.target.value)}>{knowledgePoints.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select>
      <div className="three-fields"><label>难度<select value={difficulty} onChange={(event) => setDifficulty(event.target.value as ApiDifficulty)}>{Object.entries(difficultyLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><label>题型<select value={questionType} onChange={(event) => setQuestionType(event.target.value as ApiQuestionType)}>{Object.entries(typeLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><label>数量<input type="number" min={1} max={20} value={count} onChange={(event) => setCount(Math.max(1, Math.min(20, Number(event.target.value))))} /></label></div>
      <Button disabled={busy || !config.ready || !selectedKnowledge} onClick={generate}>生成候选题</Button>
      {!config.ready && <div className="warning-box">请先启用AI、开启网络并配置Key。</div>}
    </section>

    <section className="card candidate-panel">
      <div className="section-title compact"><div><h2>候选题管理</h2><p>审核通过后才能发布到正式题库</p></div><Button kind="ghost" disabled={busy} onClick={() => run(refreshCandidates, "候选题已刷新")}>刷新</Button></div>
      {candidates.length === 0 ? <EmptyState title="暂无候选题" description="可以先生成一道候选题。" /> : <div className="candidate-list">{candidates.map((candidate) => <article key={candidate.id} className="candidate-item"><div className="candidate-meta"><span>{typeLabels[candidate.questionType]}</span><span>{difficultyLabels[candidate.difficulty]}</span><span>质量 {candidate.qualityScore}</span><b>{candidate.candidateStatus}</b></div><h3>{candidate.stem}</h3><p>验证状态：{candidate.validationStatus}</p><div className="admin-actions">{candidate.candidateStatus === "review_pending" && <><Button disabled={busy} onClick={() => candidateAction(() => aiAdminService.approve(candidate.id), "候选题已通过")}>通过</Button><Button kind="danger" disabled={busy} onClick={() => candidateAction(() => aiAdminService.reject(candidate.id), "候选题已拒绝")}>拒绝</Button></>}{candidate.candidateStatus === "approved" && <Button disabled={busy} onClick={() => candidateAction(() => aiAdminService.publish(candidate.id), "候选题已发布")}>发布到题库</Button>}</div></article>)}</div>}
    </section>
  </div>;
}

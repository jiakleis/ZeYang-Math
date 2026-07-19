import { useEffect,useState } from "react";
import { practiceService } from "@/services/practiceService";
import type { ApiPracticeDetail,ApiPracticeResult } from "@/types/api";
import type { PageKey } from "@/types/navigation";
import { Button } from "../common/Button";

const typeLabels={choice:"选择题",fill:"填空题",calculation:"计算题",solution:"解答题"} as const;
const difficultyLabels={easy:"简单",medium:"中等",hard:"困难"} as const;

export function ResultPage({go,practice,notify}:{go:(p:PageKey)=>void;practice:ApiPracticeDetail|null;notify:(s:string)=>void}) {
  const [detail,setDetail]=useState<ApiPracticeDetail|null>(practice),[result,setResult]=useState<ApiPracticeResult|null>(null),[loading,setLoading]=useState(true),[error,setError]=useState(false);
  useEffect(()=>{let active=true;const id=practice?.practice.id??sessionStorage.getItem("currentPracticeId");if(!id){setLoading(false);setError(true);return()=>{active=false}};Promise.all([practiceService.result(id),practice?Promise.resolve(practice):practiceService.get(id)]).then(([nextResult,nextDetail])=>{if(active){setResult(nextResult);setDetail(nextDetail);setLoading(false)}}).catch(e=>{if(active){setError(true);setLoading(false);notify(e instanceof Error?e.message:"结果加载失败")}});return()=>{active=false}},[practice]);
  if(loading)return <section className="result-hero"><div><h2>正在加载练习结果...</h2></div></section>;
  if(error||!result||!detail)return <section className="card empty"><h2>暂无练习结果</h2><p>请完成一次练习后查看报告</p><Button onClick={()=>go("practice")}>返回智能练习</Button></section>;
  const questions=detail.questions,errors=new Map(result.errors.map(x=>[x.questionId,x])),unanswered=new Set(result.unansweredQuestionIds);
  const advice=result.accuracy>=80?"这组题掌握得不错，可以尝试更高难度。":result.accuracy>=50?"还有部分知识点需要巩固，建议先查看错题解析。":"建议先复习错题，再完成一组基础练习。";
  return <><section className="result-hero"><div className="score"><b>{Math.round(result.score)}</b><span>/ {Math.round(result.totalScore)} 分</span><small>正确率 {Math.round(result.accuracy)}%</small></div><div><span className="eyebrow">练习已完成</span><h2>本次练习报告</h2><p>{advice}</p><div className="result-stats"><span><b>{questions.length}</b> 总题数</span><span><b>{result.correctCount}</b> 正确</span><span><b>{result.errors.length}</b> 错误</span><span><b>{unanswered.size}</b> 未作答</span></div></div></section><div className="section-title"><div><h2>答题情况</h2><p>看看哪些题已经掌握，哪些题需要复习</p></div></div><div className="result-list">{questions.map((item,i)=>{const q=item.question,errorItem=errors.get(q.id),isUnanswered=unanswered.has(q.id),pending=!errorItem&&!isUnanswered&&q.questionType!=="choice"&&q.questionType!=="fill";const state=errorItem?"wrong":isUnanswered?"unanswered":"correct";return <div className={`card result-item ${state}`} key={q.id}><div className="result-row"><span className="status-icon">{errorItem?"×":isUnanswered?"—":pending?"…":"✓"}</span><div><b>第 {i+1} 题 · {typeLabels[q.questionType]}</b><small>{q.knowledgePointName} · {difficultyLabels[q.difficulty]}</small></div><span className="answer-preview">{isUnanswered?"未作答":pending?"待批改":`标准答案：${q.standardAnswer}`}</span><strong>{errorItem||isUnanswered?0:q.totalScore} / {q.totalScore} 分</strong></div></div>})}</div><div className="bottom-actions"><Button kind="ghost" onClick={()=>go("errors")}>查看错题解析</Button><Button onClick={()=>go("practice")}>继续练习</Button></div></>;
}

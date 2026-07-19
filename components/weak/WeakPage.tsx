import { useEffect,useState } from "react";
import { learningDataApi } from "@/services/learningApi";
import type { ApiMasteryItem } from "@/types/api";
import { Progress } from "../common/Progress";
import { EmptyState } from "../common/EmptyState";

type StudentLevel="全部"|"重点复习"|"需要巩固"|"掌握良好";
function level(score:number):Exclude<StudentLevel,"全部">{return score>=80?"掌握良好":score>=50?"需要巩固":"重点复习"}
function advice(score:number){return score>=80?"保持练习，可以挑战更高难度。":score>=50?"建议完成5道同类基础题。":"先复习基础方法，再完成5道简单练习。"}
export function WeakPage() {
  const [filter,setFilter]=useState<StudentLevel>("全部"),[items,setItems]=useState<ApiMasteryItem[]>([]);
  useEffect(()=>{learningDataApi.mastery().then(x=>setItems(x.items))},[]);
  const list=items.filter(k=>filter==="全部"||level(k.score)===filter);
  return <><section className="intro card"><div className="intro-icon">◎</div><div><h2>找到薄弱点，练习更高效</h2><p>根据你的真实答题情况，优先复习需要加强的知识点。</p></div></section><div className="filters">{(["全部","重点复习","需要巩固","掌握良好"] as const).map(x=><button className={filter===x?"active":""} onClick={()=>setFilter(x)} key={x}>{x}</button>)}</div>{list.length?<div className="weak-grid">{list.map(k=><div className="card weak-card" key={k.id}><div className="weak-head"><span className="tag orange">{level(k.score)}</span><small>{k.category}</small></div><h2>{k.knowledgePointName}</h2><div className="mastery-big"><b>{Math.round(k.score)}%</b><Progress value={k.score}/></div><div className="mini-stats"><span>当前正确率<b>{k.answerCount?Math.round(k.correctCount/k.answerCount*100):0}%</b></span><span>练习次数<b>{k.practiceCount}次</b></span><span>错题数量<b>{k.wrongCount}题</b></span></div><p>{advice(k.score)}</p></div>)}</div>:<EmptyState title="暂无学习数据" description="完成一次练习后，这里会显示需要重点复习的内容"/>}</>;
}

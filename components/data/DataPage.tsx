import { useEffect,useState } from "react";
import { learningDataApi } from "@/services/learningApi";
import type { ApiLearningOverview,ApiMasteryItem } from "@/types/api";
import { Progress } from "../common/Progress";
import { StatCard } from "../common/StatCard";

function guidance(score:number){return score>=80?{status:"掌握良好",advice:"保持练习，可以尝试更高难度。"}:score>=50?{status:"需要巩固",advice:"建议再完成5道同类基础题。"}:{status:"重点复习",advice:"先回顾基础方法，再完成5道简单练习。"}}
export function DataPage() {
  const [overview,setOverview]=useState<ApiLearningOverview>({totalAnswers:0,accuracy:0,learningSeconds:0,masteredCount:0,knowledgePointCount:0,recentAccuracies:[],todayAnswers:0,weeklyAnswers:0,weeklyAccuracy:0,errorCount:0,recentPractices:[]}),[mastery,setMastery]=useState<ApiMasteryItem[]>([]);
  useEffect(()=>{learningDataApi.overview().then(setOverview);learningDataApi.mastery().then(x=>setMastery(x.items))},[]);
  const hours=(overview.learningSeconds/3600).toFixed(1);
  return <><div className="stats-row"><StatCard label="累计完成" value={`${overview.totalAnswers} 题`}/><StatCard label="综合正确率" value={`${Math.round(overview.accuracy)}%`}/><StatCard label="学习时长" value={`${hours} 小时`}/><StatCard label="掌握知识点" value={`${overview.masteredCount} / ${overview.knowledgePointCount}`}/></div><div className="dashboard-grid charts-grid"><section className="card panel"><h2>近七次正确率</h2>{overview.recentAccuracies.length?<div className="line-chart">{overview.recentAccuracies.map((x,i)=><div className="bar-point" key={i}><span style={{height:`${x}%`}}><i>{Math.round(x)}%</i></span><small>第{i+1}次</small></div>)}</div>:<p>完成练习后，这里会显示正确率变化。</p>}</section><section className="card panel"><h2>知识点掌握情况</h2>{mastery.length?mastery.slice(0,5).map(k=>{const item=guidance(k.score);return <div className="mastery-student" key={k.id}><div><b>{k.knowledgePointName}</b><span>{item.status} · {Math.round(k.score)}%</span></div><Progress value={k.score}/><p>{item.advice}</p></div>}):<p>完成练习后，这里会给出学习建议。</p>}</section></div></>;
}

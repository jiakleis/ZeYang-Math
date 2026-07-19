import { useEffect,useState } from "react";
import { learningDataApi } from "@/services/learningApi";
import type { ApiLearningOverview,ApiMasteryItem,ApiStudent } from "@/types/api";
import type { PageKey } from "@/types/navigation";
import { Button } from "../common/Button";
import { Progress } from "../common/Progress";
import { StatCard } from "../common/StatCard";

const difficultyLabels={easy:"简单",medium:"中等",hard:"困难"} as const;

export function HomePage({go,student}:{go:(p:PageKey)=>void;student:ApiStudent|null}) {
  const [mastery,setMastery]=useState<ApiMasteryItem[]>([]);
  const [overview,setOverview]=useState<ApiLearningOverview|null>(null);
  useEffect(()=>{learningDataApi.mastery().then(x=>setMastery(x.items));learningDataApi.overview().then(setOverview)},[]);
  const now=new Date();
  const dateText=new Intl.DateTimeFormat("zh-CN",{year:"numeric",month:"long",day:"numeric",weekday:"long"}).format(now);
  const goal=student?.dailyQuestionGoal??10,today=overview?.todayAnswers??0,errorCount=overview?.errorCount??0;
  const tasks=[
    {title:"今日智能练习",detail:`今天已完成 ${today} / ${goal} 题`,target:"practice" as PageKey,completed:today>=goal,icon:"✓"},
    {title:"待复习错题",detail:errorCount?`${errorCount} 题等待巩固`:"当前没有待复习错题",target:"errors" as PageKey,completed:errorCount===0,icon:"↻"},
    {title:"学习数据回顾",detail:"查看真实学习情况和薄弱知识点",target:"data" as PageKey,completed:Boolean(overview?.totalAnswers),icon:"▦"},
  ];
  const completed=tasks.filter(x=>x.completed).length;
  return <>
    <section className="welcome"><div><span className="eyebrow">{dateText}</span><h2>你好，{student?.nickname??"同学"} 👋</h2><p>每天进步一点点，今天也一起攻克数学难题吧！</p><div className="streak">🔥 已连续学习 <b>{student?.streakDays??0}</b> 天</div></div><div className="goal-ring"><div><b>{today}</b><span>/ {goal}题</span></div><small>今日目标</small></div></section>
    {!overview?<section className="card panel"><p>正在加载你的学习情况...</p></section>:overview.totalAnswers===0?<section className="card empty"><h2>开始你的第一次数学练习吧</h2><p>完成练习后，这里会显示你的学习情况</p><Button onClick={()=>go("practice")}>开始智能练习</Button></section>:<>
      <div className="section-title"><div><h2>今日学习任务</h2><p>根据你的真实学习记录更新</p></div><span className="done">已完成 {completed} / {tasks.length}</span></div>
      <div className="task-grid">{tasks.map((task,i)=><div className="task card" key={task.title}><div className={`task-icon c${i}`}>{task.icon}</div><div><b>{task.title}</b><p>{task.detail}</p></div><Button onClick={()=>go(task.target)} kind={task.completed?"soft":"primary"}>{task.completed?"查看":"开始"}</Button></div>)}</div>
      <div className="stats-row"><StatCard label="本周完成" value={`${overview.weeklyAnswers} 题`}/><StatCard label="本周正确率" value={`${Math.round(overview.weeklyAccuracy)}%`}/><StatCard label="累计学习时长" value={`${(overview.learningSeconds/3600).toFixed(1)} 小时`}/><StatCard label="连续学习" value={`${student?.streakDays??0} 天`}/></div>
      <div className="dashboard-grid"><section className="card panel"><div className="section-title compact"><div><h2>优先复习</h2><p>从掌握度较低的知识点开始</p></div></div>{mastery.slice(0,3).map(k=><div className="knowledge-row" key={k.id}><div><b>{k.knowledgePointName}</b><small>{k.category}</small></div><div className="master"><span>{Math.round(k.score)}%</span><Progress value={k.score}/></div><Button kind="ghost" onClick={()=>go("practice")}>专项练习</Button></div>)}</section><section className="card panel"><div className="section-title compact"><div><h2>掌握度分布</h2><p>来自你的真实答题记录</p></div></div><div className="donut"><div><b>{mastery.length}</b><span>知识点</span></div></div><div className="legend"><span><i className="red"/>重点复习 <b>{mastery.filter(x=>x.score<50).length}</b></span><span><i className="orange"/>需要巩固 <b>{mastery.filter(x=>x.score>=50&&x.score<80).length}</b></span><span><i className="green"/>掌握良好 <b>{mastery.filter(x=>x.score>=80).length}</b></span></div></section></div>
      <section className="card panel records"><h2>最近学习记录</h2>{overview.recentPractices.length?<table><thead><tr><th>专题名称</th><th>难度</th><th>题目数</th><th>正确率</th><th>完成时间</th></tr></thead><tbody>{overview.recentPractices.map(item=><tr key={item.id}><td>{item.title}</td><td>{difficultyLabels[item.difficulty]}</td><td>{item.questionCount}题</td><td>{Math.round(item.accuracy)}%</td><td>{new Date(item.finishedAt).toLocaleDateString("zh-CN")}</td></tr>)}</tbody></table>:<p>完成练习后，这里会显示最近记录。</p>}</section>
    </>}
  </>;
}

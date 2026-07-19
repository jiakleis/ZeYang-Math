import { useEffect,useMemo,useState } from "react";
import { learningDataApi } from "@/services/learningApi";
import type { ApiErrorBookItem } from "@/types/api";
import { Button } from "../common/Button";
import { EmptyState } from "../common/EmptyState";

const statusLabels={pending:"待复习",reviewing:"复习中",mastered:"已掌握",ignored:"已忽略"} as const;
export function ErrorsPage({notify}:{notify:(s:string)=>void}) {
  const [status,setStatus]=useState<keyof typeof statusLabels|"全部">("全部"),[query,setQuery]=useState(""),[items,setItems]=useState<ApiErrorBookItem[]>([]);
  useEffect(()=>{learningDataApi.errors().then(x=>setItems(x.items)).catch(e=>notify(e instanceof Error?e.message:"错题加载失败"))},[]);
  const list=useMemo(()=>items.filter(x=>(status==="全部"||x.status===status)&&x.title.includes(query)),[items,status,query]);
  return <><section className="card filter-panel"><div className="selects"><input placeholder="搜索错题" value={query} onChange={e=>setQuery(e.target.value)}/><select value={status} onChange={e=>setStatus(e.target.value as typeof status)}><option>全部</option>{Object.entries(statusLabels).map(([key,label])=><option value={key} key={key}>{label}</option>)}</select></div></section>{list.length?<div className="error-list">{list.map(item=><article className="card error-card" key={item.id}><div className="error-main"><span className="tag orange">{statusLabels[item.status]}</span><div><h2>{item.title}</h2><p>{item.knowledgePointName} · {new Date(item.lastErrorAt).toLocaleDateString("zh-CN")}</p><div className="compare"><div><span>你的答案</span>{item.studentAnswer||"未作答"}</div><div><span>正确答案</span>{item.standardAnswer}</div></div><section className="learning-explanation"><h3>为什么错</h3><p>{item.errorReason||"这道题的答案不正确。"}</p>{item.commonMistakes.length>0&&<><h3>下次如何避免</h3><ul>{item.commonMistakes.map((text,index)=><li key={index}>{text}</li>)}</ul></>}<h3>正确思路</h3><p>{item.explanation}</p>{item.keySteps.length>0&&<><h3>解题步骤</h3><ol>{item.keySteps.map((text,index)=><li key={index}>{text}</li>)}</ol></>}</section></div><Button onClick={()=>notify("请从智能练习选择这个知识点重新巩固")}>重新练习</Button></div></article>)}</div>:<EmptyState title="没有匹配的错题" description="完成练习后，答错的题目会出现在这里"/>}</>;
}

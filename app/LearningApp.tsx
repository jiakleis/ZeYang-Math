"use client";
import { useEffect,useState } from "react";
import { studentApi } from "@/services/learningApi";
import type { ApiPracticeDetail,ApiStudent } from "@/types/api";
import type { PageKey } from "@/types/navigation";
import { AppShell } from "@/components/layout/AppShell";
import { pagePaths } from "@/components/layout/Sidebar";
import { Toast } from "@/components/common/Toast";
import { HomePage } from "@/components/home/HomePage";
import { PracticePage } from "@/components/practice/PracticePage";
import { QuizPage } from "@/components/quiz/QuizPage";
import { ResultPage } from "@/components/result/ResultPage";
import { WeakPage } from "@/components/weak/WeakPage";
import { ErrorsPage } from "@/components/errors/ErrorsPage";
import { DataPage } from "@/components/data/DataPage";
import { SettingsPage } from "@/components/settings/SettingsPage";
import { AIAdminPage } from "@/components/ai-admin/AIAdminPage";
import { aiAdminService } from "@/services/aiAdminService";
export default function LearningApp({initialPage="home"}:{initialPage?:PageKey}) { const [page,setPage]=useState(initialPage),[toast,setToast]=useState(""),[student,setStudent]=useState<ApiStudent|null>(null),[practice,setPractice]=useState<ApiPracticeDetail|null>(null),[showAIAdmin,setShowAIAdmin]=useState(false); const notify=(message:string)=>{setToast(message);window.setTimeout(()=>setToast(""),2400)}; const go=(next:PageKey)=>{setPage(next);window.history.pushState({},"",pagePaths[next]);window.scrollTo(0,0)}; useEffect(()=>{studentApi.current().then(setStudent).catch(e=>notify(e instanceof Error?e.message:"学生数据加载失败"));aiAdminService.getConfig().then(config=>setShowAIAdmin(config.applicationMode==="self_use")).catch(()=>setShowAIAdmin(false));const onPop=()=>{const match=(Object.entries(pagePaths).find(([,path])=>path===window.location.pathname)?.[0]??"home") as PageKey;setPage(match)};window.addEventListener("popstate",onPop);return()=>window.removeEventListener("popstate",onPop)},[]); const start=(detail:ApiPracticeDetail)=>{setPractice(detail);sessionStorage.setItem("currentPracticeId",detail.practice.id);go("quiz")}; let content:React.ReactNode; if(page==="home")content=<HomePage go={go} student={student}/>; else if(page==="practice")content=<PracticePage start={start} notify={notify}/>; else if(page==="quiz")content=<QuizPage practice={practice} submit={()=>go("result")} notify={notify}/>; else if(page==="result")content=<ResultPage go={go} practice={practice} notify={notify}/>; else if(page==="weak")content=<WeakPage/>; else if(page==="errors")content=<ErrorsPage notify={notify}/>; else if(page==="data")content=<DataPage/>; else if(page==="aiAdmin")content=<AIAdminPage notify={notify}/>; else content=<SettingsPage notify={notify} student={student} onStudentChange={setStudent}/>; return <AppShell page={page} go={go} notify={notify} student={student} showAIAdmin={showAIAdmin}>{content}{toast&&<Toast message={toast}/>}</AppShell>; }

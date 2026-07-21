import type { ApiStudent } from "@/types/api";
import { nav } from "./Sidebar";
import type { PageKey } from "@/types/navigation";
export function AppHeader({page,student}:{page:PageKey;student:ApiStudent|null}) { const label=nav.find(x=>x.key===page)?.label ?? (page==="aiAdmin"?"AI增强管理":page==="quiz"?"正在答题":"练习报告"); return <header><div><span className="crumb">学习空间 / {label}</span><h1>{label}</h1></div><div className="header-user"><button className="bell">♢<em>2</em></button><div className="avatar">{student?.nickname.slice(0,1)??"泽"}</div><div><b>{student?.nickname??"加载中..."}</b><small>{student?.grade??""}</small></div></div></header>; }

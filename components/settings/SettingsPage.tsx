import { useEffect,useState } from "react";
import { studentApi } from "@/services/learningApi";
import type { ApiStudent } from "@/types/api";
import { canClearData,CLEAR_CONFIRM_TEXT } from "@/utils/settings";
import { Button } from "../common/Button";
import { Modal } from "../common/Modal";

export function SettingsPage({notify,student,onStudentChange}:{notify:(s:string)=>void;student:ApiStudent|null;onStudentChange:(s:ApiStudent)=>void}) {
  const [name,setName]=useState(student?.nickname??""),[grade,setGrade]=useState<ApiStudent["grade"]>(student?.grade??"初二"),[clearOpen,setClearOpen]=useState(false),[confirm,setConfirm]=useState("");
  useEffect(()=>{if(student){setName(student.nickname);setGrade(student.grade)}},[student]);
  const save=async()=>{try{const updated=await studentApi.updateCurrent({nickname:name,grade});onStudentChange(updated);notify("学生设置已保存")}catch(e){notify(e instanceof Error?e.message:"保存失败")}};
  return <div className="settings-grid"><section className="card setting-section"><div className="setting-head"><div className="setting-icon">AI</div><div><h2>智能辅助说明</h2><p>帮助你获得更丰富的数学训练</p></div></div><div className="safe-box">系统会根据学习内容辅助生成训练题。题目经过系统验证和审核后，才会进入学习流程。</div></section><section className="card setting-section"><div className="setting-head"><div className="setting-icon">{name.slice(0,1)||"泽"}</div><div><h2>学生设置</h2><p>设置你的称呼和当前年级</p></div></div><label>学生姓名</label><input value={name} onChange={e=>setName(e.target.value)}/><label>年级</label><select value={grade} onChange={e=>setGrade(e.target.value as ApiStudent["grade"])}><option>初一</option><option>初二</option><option>初三</option></select><Button onClick={save}>保存设置</Button></section><section className="card setting-section"><div className="setting-head"><div className="setting-icon">▣</div><div><h2>学习记录</h2><p>你的练习、错题和掌握情况会持续保留</p></div></div><div className="danger-row"><div><b>清空学习数据</b><p>当前版本暂不支持清空学习记录</p></div><Button kind="danger" onClick={()=>setClearOpen(true)}>清空数据</Button></div></section>{clearOpen&&<Modal title="确认清空学习数据" onClose={()=>setClearOpen(false)}><p>请输入“{CLEAR_CONFIRM_TEXT}”后继续。</p><input value={confirm} onChange={e=>setConfirm(e.target.value)}/><div className="modal-actions"><Button kind="ghost" onClick={()=>setClearOpen(false)}>取消</Button><Button kind="danger" disabled={!canClearData(confirm)} onClick={()=>notify("当前版本暂不支持清空学习记录")}>最终确认</Button></div></Modal>}</div>;
}

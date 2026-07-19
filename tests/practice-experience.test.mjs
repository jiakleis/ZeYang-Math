import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const page=fs.readFileSync(new URL("../components/practice/PracticePage.tsx",import.meta.url),"utf8");

test("智能练习进入时加载可开始的推荐配置",()=>{
  assert.match(page,/practiceService\.recommendation\(grade\)/);
  assert.match(page,/setCount\(recommendation\.questionCount\)/);
  assert.match(page,/practiceService\.availability/);
});

test("练习失败提示使用学生语言",()=>{
  assert.match(page,/请更换专题、题型或难度后再试/);
  assert.doesNotMatch(page,/数据库|\bQuestion\b|\bRepository\b|\bAPI\b/);
});

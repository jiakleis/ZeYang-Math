import assert from "node:assert/strict";
import test from "node:test";

test("首页可由构建产物基础渲染",async()=>{
  const workerUrl=new URL("../dist/server/index.js",import.meta.url);
  workerUrl.searchParams.set("test",`${Date.now()}`);
  const {default:worker}=await import(workerUrl.href);
  const response=await worker.fetch(
    new Request("http://localhost/",{headers:{accept:"text/html"}}),
    {ASSETS:{fetch:async()=>new Response("Not found",{status:404})}},
    {waitUntil(){},passThroughOnException(){}},
  );
  assert.equal(response.status,200);
  const html=await response.text();
  assert.match(html,/泽洋初中数学学习系统/);
  assert.match(html,/正在加载你的学习情况/);
  assert.doesNotMatch(html,/86 题|82%/);
});

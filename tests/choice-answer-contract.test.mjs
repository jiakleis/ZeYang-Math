import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const renderer=fs.readFileSync(new URL("../components/quiz/QuestionRenderer.tsx",import.meta.url),"utf8");
const quiz=fs.readFileSync(new URL("../components/quiz/QuizPage.tsx",import.meta.url),"utf8");

test("选择题显示内容但保存选项Key",()=>{
  assert.match(renderer,/onChange\(key\)/);
  assert.match(renderer,/option:option\.content/);
  assert.match(renderer,/value===key/);
  assert.match(quiz,/options:q\.options\?\?undefined/);
});

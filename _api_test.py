import json, urllib.request, urllib.error

BASE = "http://127.0.0.1:58999/api/v1"

def api(method, path, body=None):
    url = f"{BASE}{path}"
    data = json.dumps(body).encode("utf-8") if body else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())

# Step 1: 获取知识点
print("=== Step 1: 获取知识点 ===")
kps = api("GET", "/knowledge-points")
items = kps["data"]["items"]
print(f"知识点数量: {len(items)}")
for kp in items[:5]:
    print(f"  - {kp['name']} (id={kp['id']})")
# Pick a knowledge point that works with 初一 and choice questions
first_kp = {"id": "EQU_LINEAR_BASIC", "name": "一元一次方程"}
print(f"Selected: {first_kp['name']} (id={first_kp['id']})")

# Step 2: 创建练习
print("\n=== Step 2: 创建练习 ===")
body = {
    "grade": "初一",
    "knowledge_point_id": first_kp["id"],
    "difficulty": "medium",
    "question_count": 3,
    "question_types": ["choice"]
}
practice = api("POST", "/practices", body)
print(f"Response: {json.dumps(practice, ensure_ascii=False, indent=2)}")
if not practice.get("data"):
    print("FAILED. Exiting early.")
    raise SystemExit(1)
print(f"Practice ID: {practice['data']['practice']['id']}")
print(f"题目数量: {len(practice['data']['questions'])}")
for q in practice["data"]["questions"]:
    t = q["question"]["stem"]
    print(f"  Q{q['sequence']}: {t[:50]}...")

pid = practice['data']['practice']['id']

# Step 3: 保存答案
print("\n=== Step 3: 保存答案 ===")
for q in practice["data"]["questions"]:
    opt = q["question"]["options"][0]
    ans = api("PUT", f"/practices/{pid}/answers/{q['question']['id']}", {"student_answer": opt["key"], "time_used_seconds": 30})
    print(f"  Q{q['sequence']}: saved answer={opt['key']}")

# Step 4: 提交练习
print("\n=== Step 4: 提交练习 ===")
submit = api("POST", f"/practices/{pid}/submit")
print(f"  Status: {submit['data']['status']}")

# Step 5: 获取结果
print("\n=== Step 5: 获取结果 ===")
result = api("GET", f"/practices/{pid}/result")
d = result["data"]
print(json.dumps(d, ensure_ascii=False, indent=2))

# Step 6: 错题本
print("\n=== Step 6: 错题本 ===")
try:
    errors = api("GET", "/learning-data/error-book")
    print(f"错题数量: {len(errors.get('data', {}).get('items', []))}")
except Exception as e:
    print(f"Error book: {e}")

# Step 7: 学习数据
print("\n=== Step 7: 学习数据 ===")
try:
    summary = api("GET", "/learning-data/summary")
    print(json.dumps(summary.get("data", {}), ensure_ascii=False, indent=2))
except Exception as e:
    print(f"Summary: {e}")

print("\nDone!")
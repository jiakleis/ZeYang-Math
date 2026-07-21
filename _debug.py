import json, urllib.request

BASE = "http://127.0.0.1:9885"

# Debug generation response
body = json.dumps({
    "knowledge_point_id": "EQU_LINEAR_BASIC",
    "knowledge_point_name": "一元一次方程",
    "difficulty": "medium",
    "question_types": ["choice"],
    "count": 2,
    "prompt_version": "question-generation.v1",
}).encode()

req = urllib.request.Request(f"{BASE}/api/v1/ai/generation/candidates", data=body, method="POST", headers={"Content-Type": "application/json"})
r = urllib.request.urlopen(req)
d = json.loads(r.read())
print("Status code:", r.getcode())
print("Success:", d.get("success"))
print("Data keys:", list(d["data"].keys()))
print("Status:", d["data"].get("status"))
print("Generated count:", d["data"].get("generated_count"))
print("Requested count:", d["data"].get("requested_count"))
print("Candidates count:", len(d["data"].get("candidates", [])))
if d["data"].get("candidates"):
    c = d["data"]["candidates"][0]
    print("First candidate keys:", list(c.keys()))
    print("First candidate_id:", c.get("candidate_id"))
    print("First candidateId:", c.get("candidateId"))
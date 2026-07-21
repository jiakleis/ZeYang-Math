import json, urllib.request, urllib.error

BASE = "http://127.0.0.1:9885"
PASS = 0
FAIL = 0
results = []

def test(name, url, method="GET", body=None, expect_status=200, checks=None):
    global PASS, FAIL
    print(f"\n[{name}]")
    try:
        req = urllib.request.Request(url, data=body, method=method, headers={"Content-Type": "application/json"} if body else {})
        r = urllib.request.urlopen(req)
        d = json.loads(r.read())
        code = r.getcode()
        print(f"  Status: {code}")
        if code != expect_status:
            print(f"  FAIL: expected {expect_status}, got {code}")
            FAIL += 1; results.append((name, "FAIL", f"status {code}")); return
        if checks:
            for check_name, fn in checks.items():
                ok = fn(d)
                print(f"  {check_name}: {'PASS' if ok else 'FAIL'}")
                PASS += 1 if ok else 0; FAIL += 0 if ok else 1
                results.append((f"{name}:{check_name}", "PASS" if ok else "FAIL", ""))
        else:
            PASS += 1; results.append((name, "PASS", ""))
    except urllib.error.HTTPError as e:
        code = e.code; body_text = e.read().decode()[:200]
        print(f"  Status: {code}"); print(f"  Body: {body_text}")
        if code == expect_status:
            PASS += 1; results.append((name, "PASS", f"expected {code}"))
        else:
            FAIL += 1; results.append((name, "FAIL", f"status {code}"))
    except Exception as e:
        print(f"  ERROR: {e}")
        FAIL += 1; results.append((name, "FAIL", str(e)))


# ===== STEP 2: Admin Mode Config =====
print("=" * 60)
print("STEP 2: Admin Mode (self_use) Verification")
print("=" * 60)

test("2.1 AI config mode", f"{BASE}/api/v1/ai/config", checks={
    "mode=self_use": lambda d: d["data"]["applicationMode"] == "self_use",
    "aiEnabled=false": lambda d: d["data"]["aiEnabled"] == False,
    "networkEnabled=false": lambda d: d["data"]["networkEnabled"] == False,
    "ready=false": lambda d: d["data"]["ready"] == False,
})


# ===== STEP 3: Test Key Save =====
print("\n" + "=" * 60)
print("STEP 3: Test Key Save")
print("=" * 60)

test("3.1 Save test key", f"{BASE}/api/v1/ai/credentials/deepseek", method="PUT",
     body=json.dumps({"api_key": "sk-test-key-12345678"}).encode(), checks={
     "has_credential": lambda d: d["data"]["hasCredential"] == True
})
test("3.2 Config after key save", f"{BASE}/api/v1/ai/config", checks={
    "hasCredential=true": lambda d: d["data"]["hasCredential"] == True,
})
test("3.3 Delete test key", f"{BASE}/api/v1/ai/credentials/deepseek", method="DELETE", checks={
    "has_credential=false": lambda d: d["data"]["hasCredential"] == False,
})
test("3.4 Config after key delete", f"{BASE}/api/v1/ai/config", checks={
    "hasCredential=false": lambda d: d["data"]["hasCredential"] == False,
})


# ===== STEP 4: AI Disabled State =====
print("\n" + "=" * 60)
print("STEP 4: AI Disabled - Test Connection Blocked")
print("=" * 60)

test("4.1 Test connection (ai disabled)", f"{BASE}/api/v1/ai/config/test", method="POST", expect_status=403)


# ===== STEP 5: Enable AI + Network =====
print("\n" + "=" * 60)
print("STEP 5: Enable AI + Network")
print("=" * 60)

test("5.1 Enable networkEnabled", f"{BASE}/api/v1/ai/config", method="PUT",
     body=json.dumps({"networkEnabled": True}).encode(), checks={
     "networkEnabled=true": lambda d: d["data"]["networkEnabled"] == True,
})
test("5.2 Enable aiEnabled", f"{BASE}/api/v1/ai/config", method="PUT",
     body=json.dumps({"aiEnabled": True}).encode(), checks={
     "aiEnabled=true": lambda d: d["data"]["aiEnabled"] == True,
})
test("5.3 Config after enable", f"{BASE}/api/v1/ai/config", checks={
    "aiEnabled=true": lambda d: d["data"]["aiEnabled"] == True,
    "networkEnabled=true": lambda d: d["data"]["networkEnabled"] == True,
    "ready=true": lambda d: d["data"]["ready"] == True,
})

# test_connection requires provider=deepseek; fake provider returns 403 (expected)
test("5.4 Test connection (fake provider)", f"{BASE}/api/v1/ai/config/test", method="POST", expect_status=403)


# ===== STEP 6: Candidate Flow (fake mode) =====
print("\n" + "=" * 60)
print("STEP 6: Candidate Flow (fake mode)")
print("=" * 60)

test("6.1 Generate candidates", f"{BASE}/api/v1/ai/generation/candidates", method="POST",
     body=json.dumps({
         "knowledge_point_id": "EQU_LINEAR_BASIC",
         "knowledge_point_name": "一元一次方程",
         "difficulty": "medium",
         "question_types": ["choice"],
         "count": 2,
         "prompt_version": "question-generation.v1",
     }).encode(), checks={
     "status=succeeded": lambda d: d["data"]["status"] == "succeeded",
     "generatedCount>0": lambda d: d["data"]["generatedCount"] >= 1,
     "has_candidates": lambda d: len(d["data"]["candidates"]) >= 1,
})

# Get candidateId
r = urllib.request.urlopen(urllib.request.Request(
    f"{BASE}/api/v1/ai/generation/candidates",
    data=json.dumps({
        "knowledge_point_id": "NUM_RATIONAL_OPERATION", "knowledge_point_name": "有理数运算",
        "difficulty": "easy", "question_types": ["choice"], "count": 1,
        "prompt_version": "question-generation.v1",
    }).encode(),
    method="POST", headers={"Content-Type": "application/json"}
))
gen_data = json.loads(r.read())
candidate_id = gen_data["data"]["candidates"][0]["candidateId"]
print(f"  Generated candidateId: {candidate_id}")

test("6.2 List candidates", f"{BASE}/api/v1/ai/candidates", checks={
    "total>0": lambda d: d["data"]["total"] > 0,
})
test(f"6.3 Get candidate", f"{BASE}/api/v1/ai/candidates/{candidate_id}", checks={
    "candidate_exists": lambda d: d["data"]["candidateId"] == candidate_id,
})
test(f"6.4 Approve candidate", f"{BASE}/api/v1/ai/candidates/{candidate_id}/approve", method="POST",
     body=json.dumps({"reviewer_id": "admin", "comment": "审核通过"}).encode(), checks={
     "approved": lambda d: d["success"],
})
test(f"6.5 Publish candidate", f"{BASE}/api/v1/ai/candidates/{candidate_id}/publish", method="POST", checks={
    "published": lambda d: d["success"],
})


# ===== STEP 7: Persistence =====
print("\n" + "=" * 60)
print("STEP 7: Config Persistence")
print("=" * 60)

test("7.1 Read back after toggle", f"{BASE}/api/v1/ai/config", checks={
    "aiEnabled_still_true": lambda d: d["data"]["aiEnabled"] == True,
    "networkEnabled_still_true": lambda d: d["data"]["networkEnabled"] == True,
})

urllib.request.urlopen(urllib.request.Request(
    f"{BASE}/api/v1/ai/config", data=json.dumps({"networkEnabled": False}).encode(),
    method="PUT", headers={"Content-Type": "application/json"}
))
test("7.2 Toggle off persists", f"{BASE}/api/v1/ai/config", checks={
    "networkEnabled=false": lambda d: d["data"]["networkEnabled"] == False,
})

urllib.request.urlopen(urllib.request.Request(
    f"{BASE}/api/v1/ai/config", data=json.dumps({"networkEnabled": True}).encode(),
    method="PUT", headers={"Content-Type": "application/json"}
))
test("7.3 Toggle on persists", f"{BASE}/api/v1/ai/config", checks={
    "networkEnabled=true": lambda d: d["data"]["networkEnabled"] == True,
})


print(f"\n{'='*60}")
print(f"FINAL: PASS={PASS}, FAIL={FAIL}")
print(f"{'='*60}")
import sys
sys.path.insert(0, ".")
import httpx

r = httpx.post(
    "http://127.0.0.1:2024/api/chat",
    json={"thread_id": "t99", "message": "什么是Harness Engineering"},
    timeout=120,
)
data = r.json()
ans = data["answer"]
print("len:", len(ans))
print("has 参考资料:", "参考资料" in ans)
print("has 参考:", "参考" in ans)
print("has ---:", "---" in ans)
print("tail150:", repr(ans[-150:]))

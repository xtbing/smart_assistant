import sys
sys.path.insert(0, ".")
from langchain_core.messages import HumanMessage
from my_agent.agent import graph

config = {"configurable": {"thread_id": "probe2"}}
list(graph.stream(
    {"messages": [HumanMessage(content="写一篇介绍Python的文章")]},
    config=config, stream_mode="messages",
))
state = graph.get_state(config)
print("next:", state.next)
print("values keys:", list((state.values or {}).keys()))
v = state.values or {}
print("outline in values:", repr(v.get("outline"))[:80])
print("topic in values:", repr(v.get("topic"))[:80])
print("has interrupts attr:", hasattr(state, "interrupts"))
try:
    print("state.interrupts:", state.interrupts)
except Exception as e:
    print("interrupts err:", e)

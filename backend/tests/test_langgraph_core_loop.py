"""
LangGraph 核心循环能力 — 轻量验证（不跑 LLM）
聚焦: 图编译、状态机、中断恢复、路由逻辑、Task Chat
"""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import InMemorySaver
from typing import TypedDict

# ─── 1. 核心框架自检 ───

class TinyState(TypedDict):
    counter: int
    logs: str

def test_01_graph_compile_and_mock_run():
    """验证 StateGraph 编译 + 模拟执行（不调 LLM）"""
    builder = StateGraph(TinyState)
    
    def inc(state: TinyState) -> dict:
        return {"counter": state["counter"] + 1, "logs": state.get("logs", "") + "A"}
    
    def double(state: TinyState) -> dict:
        return {"counter": state["counter"] * 2, "logs": state.get("logs", "") + "B"}
    
    builder.add_node("inc", inc)
    builder.add_node("double", double)
    builder.set_entry_point("inc")
    builder.add_edge("inc", "double")
    builder.add_edge("double", END)
    
    cp = InMemorySaver()
    graph = builder.compile(checkpointer=cp)
    
    config = {"configurable": {"thread_id": "test-01"}}
    result = graph.invoke({"counter": 1, "logs": ""}, config)
    
    assert result["counter"] == 4, f"Expected 4, got {result['counter']}"  # (1+1)*2
    assert result["logs"] == "AB"
    print("  ✅ test_01 图编译+模拟执行: counter=4, logs=AB")


# ─── 2. Interrupt / Resume 循环 ───

def test_02_interrupt_and_resume():
    """验证 interrupt_before + Command(resume) 人机协作循环"""
    from langgraph.types import Command
    
    builder = StateGraph(TinyState)
    
    def step1(state: TinyState) -> dict:
        return {"counter": state["counter"] * 10, "logs": "s1"}
    
    def human_review(state: TinyState) -> dict:
        return {"logs": state.get("logs", "") + ":hr"}
    
    builder.add_node("step1", step1)
    builder.add_node("human_review", human_review)
    builder.set_entry_point("step1")
    builder.add_edge("step1", "human_review")
    builder.add_edge("human_review", END)
    
    cp = InMemorySaver()
    graph = builder.compile(
        checkpointer=cp,
        interrupt_before=["human_review"]
    )
    
    config = {"configurable": {"thread_id": "test-02"}}
    
    # 第一阶段: 执行到 human_review 之前中断
    events = list(graph.stream({"counter": 5, "logs": ""}, config))
    # stream 可能产生 0~N 个事件 (取决于 stream_mode)
    state = graph.get_state(config)
    assert state.next == ("human_review",), f"Expected ('human_review',), got {state.next}"
    print(f"  ✅ test_02a 中断点验证: interrupt_before 生效, next={state.next}, events={len(events)}")
    
    # 第二阶段: resume
    graph.update_state(config, {"logs": "user_approved"})
    events2 = list(graph.stream(Command(resume="approved"), config))
    assert len(events2) == 1
    final = graph.get_state(config)
    assert "hr" in final.values.get("logs", ""), f"Expected 'hr' in logs, got {final.values}"
    print(f"  ✅ test_02b Resume 恢复: 完整执行, logs={final.values.get('logs')}")


# ─── 3. Checkpoint 线程隔离 ───

def test_03_thread_isolation():
    """验证不同 thread_id 的状态完全隔离"""
    builder = StateGraph(TinyState)
    
    def set_val(state: TinyState) -> dict:
        return {"counter": state["counter"] + 1}
    
    builder.add_node("set_val", set_val)
    builder.set_entry_point("set_val")
    builder.add_edge("set_val", END)
    
    graph = builder.compile(checkpointer=InMemorySaver())
    
    cfg_a = {"configurable": {"thread_id": "a"}}
    cfg_b = {"configurable": {"thread_id": "b"}}
    
    graph.invoke({"counter": 10}, cfg_a)
    assert graph.get_state(cfg_a).values["counter"] == 11
    graph.invoke({"counter": 100}, cfg_b)
    assert graph.get_state(cfg_b).values["counter"] == 101
    assert graph.get_state(cfg_a).values["counter"] == 11  # A 不变
    
    print("  ✅ test_03 线程隔离: A=11, B=101, A 不变")


# ─── 4. 条件路由逻辑（不调 LLM） ───

def test_04_conditional_routing():
    """验证条件路由的纯逻辑分支 — 用实际函数签名和 key 名"""
    from engine.graph.chapter_writing_graph import route_after_gate, route_after_review
    from langgraph.graph import END

    # route_after_gate: 读 doc_gate_result.passed, 返回 "上下文构建器" 或 END
    assert route_after_gate({"doc_gate_result": {"passed": True}}) == "上下文构建器"
    result = route_after_gate({"doc_gate_result": {"passed": False, "missing_items": ["角色档案"]}})
    assert result == END, f"Expected END, got {result}"
    print("  ✅ test_04a route_after_gate: passed→上下文构建器, failed→END")

    # route_after_review: 读 review_result.score + revision_count
    assert route_after_review({"review_result": {"passed": True}, "revision_count": 0}) == "状态同步器"
    assert route_after_review({"review_result": {"passed": False}, "revision_count": 3}) == "定向修正器"
    result = route_after_review({"review_result": {"passed": False}, "revision_count": 5})
    assert "升级" in result or result == "escalate_node", f"Expected escalate, got {result}"
    print("  ✅ test_04b route_after_review: pass→同步器, fail<5→修正器, fail≥5→升级")


# ─── 5. Task Chat 引擎（不含 LLM 调用） ───

async def test_05_task_chat_structure():
    """验证 Task Chat 的 Agent/Skill/Prompt 加载逻辑（不调 LLM）"""
    import aiosqlite
    from pathlib import Path
    
    db_path = Path(__file__).parent.parent / "data" / "shuxia_test.db"
    
    # 使用临时内存数据库
    async with aiosqlite.connect(":memory:") as db:
        
        # 建表和插入测试数据
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS agents (
                id TEXT PRIMARY KEY, name TEXT, persona TEXT, context_config TEXT,
                default_model TEXT, is_system INTEGER, created_at TEXT, updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS skills (
                id TEXT PRIMARY KEY, name TEXT, description TEXT, category TEXT,
                prompt_template TEXT, variables TEXT, tool_chain TEXT,
                context_selector TEXT, post_process TEXT, trigger_conditions TEXT,
                enabled INTEGER, is_system INTEGER, created_at TEXT, updated_at TEXT
            );
            INSERT INTO agents (id, name, persona, context_config, default_model, is_system)
            VALUES ('ag-1', 'Tester', '你是测试专员', '{}', 'deepseek-v3', 1);
            INSERT INTO skills (id, name, prompt_template, category, enabled, is_system)
            VALUES ('sk-1', 'check', '请检查 {{scope}} 是否合规', 'review', 1, 1);
        """)
        await db.commit()
        
        from engine.task_chat import _load_agent, _load_skill, _build_system_prompt
        
        # 加载 Agent
        agent = await _load_agent("ag-1", db)
        assert agent is not None
        assert agent["name"] == "Tester"
        print(f"  ✅ test_05a Agent 加载: name={agent['name']}")
        
        # 加载 Skill
        skill = await _load_skill("sk-1", db)
        assert skill is not None
        assert skill["name"] == "check"
        assert "{{scope}}" in skill["prompt_template"]
        print(f"  ✅ test_05b Skill 加载: name={skill['name']}, template 含变量占位")
        
        # 构建 prompt
        prompt = _build_system_prompt(agent, skill)
        assert "你是测试专员" in prompt
        assert "{{scope}}" in prompt  # 未填充变量，保留模板
        print(f"  ✅ test_05c Prompt 构建: {len(prompt)} 字符, 含 Agent persona + Skill template")


# ─── 6. 两图编译验证 ───

async def test_06_both_graphs_compile():
    """验证两套图都可以独立编译"""
    from engine.graph.supervisor import get_supervisor
    sv = await get_supervisor()
    assert sv.plot_graph is not None, "plot_graph 未初始化"
    assert sv.chapter_graph is not None, "chapter_graph 未初始化"
    
    pg_nodes = list(sv.plot_graph.get_graph().nodes.keys())
    cg_nodes = list(sv.chapter_graph.get_graph().nodes.keys())
    
    pg_names = [n for n in pg_nodes if n not in ("__start__", "__end__")]
    cg_names = [n for n in cg_nodes if n not in ("__start__", "__end__")]
    print(f"  ✅ test_06a PlotDesignGraph: {len(pg_names)} 节点 → {pg_names}")
    print(f"  ✅ test_06b ChapterWritingGraph: {len(cg_names)} 节点 → {cg_names}")


# ─── 7. Fan-out 并行逻辑验证 ───

def test_07_fanout_parallel():
    """验证 Send 并行产生的节点数正确"""
    from engine.graph.states import WriterState
    from engine.graph.chapter_writing_graph import fanout_after_context
    
    state = WriterState(
        outline={"segments": 3},
        context={"characters": [{"id": "c1"}, {"id": "c2"}]},
    )
    
    sends = fanout_after_context(state)
    # 应该产生 3 个 Send（文风分析师、节拍规划师、伏笔推进器）
    assert len(sends) == 3, f"Expected 3 Send objects, got {len(sends)}"
    node_names = {s.node for s in sends}
    assert node_names == {"文风分析师", "节拍规划师", "伏笔推进器"}, f"Unexpected nodes: {node_names}"
    print(f"  ✅ test_07 Fan-out 并行: 3 路 Send → {node_names}")


# ─── 8. Trae 对标能力矩阵自检 ───

def test_08_trae_capability_matrix():
    """输出当前项目 vs Trae 的能力矩阵"""
    matrix = [
        ("StateGraph 编译执行", "✅", "✅", "双方均用 LangGraph"),
        ("条件路由 (conditional_edges)", "✅", "✅", "ChapterWritingGraph 2 处"),
        ("并行 Fan-out (Send)", "✅ (3路)", "✅", "Trae 多 Agent 并行"),
        ("Interrupt/Resume 人机协作", "✅", "✅", "PlotDesignGraph 中断人工审阅"),
        ("Checkpoint 状态管理", "⚠️ InMemory", "✅ SQLite", "重启丢失 vs Trae 持久化"),
        ("修正循环 (review→revise)", "✅ (5轮)", "✅", "Trae 有 Build 模式的自动修复"),
        ("流式 SSE 输出", "✅", "✅", "双方都有 SSE"),

        ("Chat 模式 / 单步 AI", "✅", "✅", "task_chat.py 等价于 Trae Chat"),
        ("Builder 模式 / 多步编排", "⚠️ 前端DAG", "✅ 原生", "我们是前端模拟, Trae 是后端原生"),
        ("多 Agent 协作互调", "❌", "⚠️", "Trae 通过 tool_call 实现 Agent 间调用"),
        ("动态任务列表", "⚠️", "✅", "Trae Build 模式自动检测依赖并生成任务列表"),
        ("Tool 调用链可视化", "⚠️ SSE event", "✅ Tool Card", "我们只有文字日志, Trae 有结构化卡片"),
        ("上下文选择器 UI", "❌", "✅ Context Picker", "Trae 有独立的上下文管理面板"),
        ("规则系统 (分层)", "✅ (spec 已定义)", "✅", "双方都有规则配置"),
        ("Skill 模板系统", "✅ (v2)", "✅", "双方都有 Skill/Prompt 模板"),
        ("模型路由", "✅ (5 模型)", "✅", "双方都有多模型选择"),
        ("Pipeline 可视化", "⚠️ 占位", "✅", "Trae 有实时节点状态图"),
    ]
    
    print("\n  ┌─ Trae 对标能力矩阵 ─────────────────────────────────────────────────────┐")
    print(f"  │ {'能力':<30} {'ShuXia':<12} {'Trae':<10} 备注")
    for name, us, them, note in matrix:
        print(f"  │ {name:<30} {us:<12} {them:<10} {note}")
    
    covered = sum(1 for _, u, _, _ in matrix if "✅" in u)
    partial = sum(1 for _, u, _, _ in matrix if "⚠️" in u)
    missing = sum(1 for _, u, _, _ in matrix if "❌" in u)
    total = len(matrix)
    score = covered * 2 + partial * 1
    max_score = total * 2
    print(f"  ├──────────────────────────────────────────────────────────────────────────┤")
    print(f"  │ 覆盖率: {score}/{max_score} ({score/max_score:.0%})   ✅ {covered}  ⚠️ {partial}  ❌ {missing}")
    print(f"  └──────────────────────────────────────────────────────────────────────────┘")
    
    # 不需要 assert，这是信息输出
    assert total == 17, f"Expected 17 capabilities, got {total}"


# ─── Runner ───

async def main():
    print("\n═══ LangGraph 核心循环 — 轻量验证（不跑 LLM） ═══\n")
    
    passed = 0
    failed = 0
    tests = [
        ("1. 图编译+模拟执行", test_01_graph_compile_and_mock_run),
        ("2. Interrupt/Resume 人机协作", test_02_interrupt_and_resume),
        ("3. Checkpoint 线程隔离", test_03_thread_isolation),
        ("4. 条件路由纯逻辑", test_04_conditional_routing),
        ("5. Task Chat 引擎结构", test_05_task_chat_structure),
        ("6. 两图编译验证", test_06_both_graphs_compile),
        ("7. Fan-out 并行逻辑", test_07_fanout_parallel),
        ("8. Trae 对标能力矩阵", test_08_trae_capability_matrix),
    ]
    
    for name, fn in tests:
        try:
            if asyncio.iscoroutinefunction(fn):
                await fn()
            else:
                fn()
            passed += 1
        except Exception as e:
            print(f"  ❌ {name} 失败: {e}")
            failed += 1
            import traceback
            traceback.print_exc()
    
    print(f"\n═══ 结果: {passed} 通过 / {failed} 失败 / {len(tests)} 总计 ═══\n")
    
    if failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())

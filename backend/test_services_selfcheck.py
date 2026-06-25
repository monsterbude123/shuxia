# -*- coding: utf-8 -*-
"""自检: evaluate_service + audit_service 基本功能"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from subculture.services.evaluate_service import evaluate_chapter, combat_score, drama_score, theme_check
from subculture.services.audit_service import ripple_analysis, foreshadow_audit, constitution_audit, creative_audit

# ── evaluate_service ──
sample_combat = """
陆之一屏息潜伏在管道中。灵子流在狭窄空间里嗡嗡作响。
他疾冲而出，劈向严峰的后背。轰！灵场爆炸的碎屑在眼中飞舞。
不料严峰竟然翻身反制，一掌拍来。陆之一闪入暗处。
"""

sample_drama = """
苏晚晴沉默地看着窗外。许久，她才转过身来。
"你真的决定要走了？"她的声音颤抖。
陆之一没有说话。只是凝视着她的眼睛。
"我明白了。"她笑了，却比哭更让人心碎。
"""

sample_theme = """
陆之一打开示波器，灵场耦合频率稳定在2.4GHz。热力学第二定律决定了灵压衰退不可逆。
修真者从未见过这种量化分析方式。他们无法理解为什么一个凡人能看穿灵子流。
这就是认知差——不是力量差，是视角差。
"""

# Test evaluate
r = evaluate_chapter(sample_combat + sample_drama + sample_theme)
assert "overall_score" in r, "evaluate: missing overall_score"
assert "dimensions" in r and len(r["dimensions"]) == 6, f"evaluate: expected 6 dims, got {len(r.get('dimensions',{}))}"
assert "sub_factors" in r, "evaluate: missing sub_factors"
print(f"  evaluate: overall={r['overall_score']}, dims={list(r['dimensions'].keys())}")

# Test combat
c = combat_score(sample_combat)
assert "overall_score" in c, "combat: missing overall_score"
assert "dimensions" in c and len(c["dimensions"]) == 4, f"combat: expected 4 dims, got {len(c.get('dimensions',{}))}"
assert c["is_combat"] or not c["is_combat"], "combat: missing is_combat"
print(f"  combat: score={c['overall_score']}, grade={c['grade']}, is_combat={c['is_combat']}")

# Test drama
d = drama_score(sample_drama)
assert "temperature" in d, "drama: missing temperature"
assert "temperature_band" in d, "drama: missing temperature_band"
print(f"  drama: temp={d['temperature']}, band={d['temperature_band']}")

# Test theme
t = theme_check(sample_theme)
assert "final_score" in t, "theme: missing final_score"
assert "deviations" in t, "theme: missing deviations"
print(f"  theme: score={t['final_score']}, gate={t['gate']}, deviations={len(t['deviations'])}")

# ── audit_service ──
# Ripple
graph = {"A": ["B", "C"], "B": ["D", "E"], "C": ["F"], "D": ["G", "H"]}
rip = ripple_analysis("A", graph, max_hops=4)
assert rip["total_affected"] > 0, "ripple: no affected nodes"
assert rip["hops"], "ripple: no hops"
print(f"  ripple: affected={rip['total_affected']}, severity={rip['severity_label']}, hops={len(rip['hops'])}")

# Foreshadow
fs = foreshadow_audit([
    {"status": "resolved", "description": "a"},
    {"status": "triggered", "description": "b"},
    {"status": "planted", "description": "c"},
    {"status": "resolved", "description": "d"},
])
assert fs["total"] == 4, f"foreshadow: expected 4, got {fs['total']}"
assert fs["recovery_rate"] == 50.0, f"foreshadow: expected 50%, got {fs['recovery_rate']}"
print(f"  foreshadow: total={fs['total']}, rate={fs['recovery_rate']}%, status={fs['status']}")

# Constitution
const = constitution_audit([
    {"number": 1, "title": "测试章", "content": "修真者用神识追踪可疑的灵压波动。调取监控是宗门规矩。"},
])
assert const["total_violations"] > 0, "constitution: expected violations"
print(f"  constitution: violations={const['total_violations']}, chapters={const['total_chapters']}")

# Creative
cre = creative_audit([
    {"number": 1, "title": "测试章", "content": "陆之一和小真分析了灵场频率。苏晚晴沉默地看着数据。"},
])
assert cre["total_chapters"] == 1, "creative: expected 1 chapter"
assert "陆之一" in cre["character_appearances"], "creative: 陆之一 not found"
print(f"  creative: chapters={cre['total_chapters']}, chars={list(cre['character_appearances'].keys())}")

print("\n全部测试通过 ✅")

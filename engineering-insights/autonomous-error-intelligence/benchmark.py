"""Measure deterministic in-process advisory evaluation; excludes I/O and inference."""
import json, platform, statistics, time
from pathlib import Path
from demo import evaluate, latest_outcome
CASES=json.loads(Path(__file__).with_name("scenarios.json").read_text())
ROUNDS=7
REPETITIONS=1000

def benchmark():
    policies={"baseline":latest_outcome,"evidence_aware":evaluate}
    timings={k:[] for k in policies}
    for fn in policies.values():
        for c in CASES: fn(c["request"],c["events"])
    for round_index in range(ROUNDS):
        order=list(policies) if round_index%2==0 else list(reversed(policies))
        for name in order:
            fn=policies[name]
            start=time.perf_counter_ns()
            for _ in range(REPETITIONS):
                for c in CASES: fn(c["request"],c["events"])
            timings[name].append((time.perf_counter_ns()-start)/(REPETITIONS*len(CASES)))
    return {"python":platform.python_version(),"platform":platform.system(),
            "clock":"perf_counter_ns","rounds":ROUNDS,"repetitions_per_round":REPETITIONS,
            "decisions_per_round_per_policy":REPETITIONS*len(CASES),
            "timing_unit":"ns/decision (corpus mean per round)",
            "policies":{k:{"samples":v,"median":statistics.median(v),"min":min(v),"max":max(v)} for k,v in timings.items()},
            "limitations":"Local microbenchmark only; no LLM, disk I/O, network, authorization, real operation, or statistical workload inference."}
if __name__=="__main__": print(json.dumps(benchmark(),indent=2))

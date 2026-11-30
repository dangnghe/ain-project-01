import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "starter"))

import graph as gmod
import student_core as core

REPS = 60


def measure(graph, scenario, name, runner):
    blocked = scenario.get("constraints", {}).get("blocked_edges")
    accessible = bool(scenario.get("constraints", {}).get("accessible_only", False))
    costs, expanded, frontier, runtime = [], [], [], []
    for _ in range(REPS):
        stats = {}
        started = time.perf_counter()
        path, nodes = runner(graph, scenario, blocked, accessible, stats)
        runtime.append((time.perf_counter() - started) * 1000.0)
        cost = core.path_cost(graph, path, "distance", blocked, accessible)
        if cost is not None:
            costs.append(cost)
        expanded.append(stats.get("expanded", nodes))
        frontier.append(stats.get("frontier_peak", 0))
    return {
        "scenario": scenario["id"],
        "algorithm": name,
        "cost": round(statistics.mean(costs), 1) if costs else None,
        "expanded": round(statistics.mean(expanded), 2),
        "frontier": round(statistics.mean(frontier), 2),
        "runtime_ms": round(statistics.mean(runtime), 4),
        "runtime_sd": round(statistics.stdev(runtime), 4),
    }


def main():
    graph = gmod.load_graph()
    scenarios = gmod.load_scenarios()["scenarios"]
    heuristic = core.make_heuristic("euclidean")

    runners = {
        "BFS": lambda g, s, b, a, st: core.bfs(g, s["start"], s["end"], b, a, stats=st),
        "GBFS": lambda g, s, b, a, st: core.greedy(
            g, s["start"], s["end"], heuristic, b, a, stats=st
        ),
        "A*": lambda g, s, b, a, st: core.astar(
            g, s["start"], s["end"], heuristic, "distance", b, a, stats=st
        ),
    }

    rows = []
    for scenario in scenarios:
        for name, runner in runners.items():
            rows.append(measure(graph, scenario, name, runner))

    print("scenario,algorithm,cost_m,expanded,frontier,runtime_ms,runtime_sd")
    for row in rows:
        print(
            f"{row['scenario']},{row['algorithm']},{row['cost']},{row['expanded']},"
            f"{row['frontier']},{row['runtime_ms']},{row['runtime_sd']}"
        )

    summary = {}
    for name in runners:
        with_path = [r for r in rows if r["algorithm"] == name and r["cost"] is not None]
        summary[name] = {
            "mean_cost": round(statistics.mean(r["cost"] for r in with_path), 2),
            "mean_expanded": round(statistics.mean(r["expanded"] for r in with_path), 2),
            "mean_frontier": round(statistics.mean(r["frontier"] for r in with_path), 2),
            "mean_runtime_ms": round(statistics.mean(r["runtime_ms"] for r in with_path), 4),
        }
    print()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

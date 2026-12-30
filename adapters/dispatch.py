"""Plan the next authorized T3 dispatch from an in-memory snapshot. Launch nothing."""

import json
import sys
from graphlib import TopologicalSorter


def names(values):
    if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
        raise ValueError("Expected a list of nonempty names")
    return set(values)


def plan(tasks, native_free, t3_free, single_thread=False):
    """Free counts already exclude running tasks. Null T3 capacity needs an admission check."""
    if type(single_thread) is not bool or not isinstance(tasks, dict):
        raise ValueError("Expected a task map and a boolean single_thread flag")
    for count in (native_free, 0 if t3_free is None else t3_free):
        if type(count) is not int or count < 0:
            raise ValueError("Invalid free capacity")
    free = {"native": native_free, "t3": 1 if t3_free is None else t3_free}
    needs, readers, writers = {}, set(), set()
    ready, waiting = {}, {}
    for name, task in tasks.items():
        names([name])
        if not isinstance(task, dict) or set(task) - {"state", "after", "reads", "writes", "routes", "verify"}:
            raise ValueError(f"Invalid task fields for {name}")
        state = task.get("state", "pending")
        if state not in ("pending", "running", "done", "failed", "blocked"):
            raise ValueError(f"Unknown state for {name}")
        needs[name] = names(task.get("after", []))
        reads, writes = names(task.get("reads", [])), names(task.get("writes", []))
        if "verify" in task:
            needs[name].update(names([task["verify"]]))
            if writes:
                raise ValueError("Independent verification must be read-only")
        if needs[name] - tasks.keys():
            raise ValueError(f"Unknown prerequisite for {name}")
        if state == "running":
            if writers & (reads | writes) or readers & writes:
                raise ValueError(f"Conflicting running task: {name}")
            readers.update(reads)
            writers.update(writes)
        elif state == "pending":
            routes = names(task["routes"])
            if routes - free.keys():
                raise ValueError(f"Unknown route for {name}")
            ready[name] = routes, reads, writes
        elif state != "done":
            waiting[name] = state
    TopologicalSorter(needs).prepare()

    def prerequisites_met(name):
        return all(tasks[dep].get("state") == "done" for dep in needs[name])

    for name, task in tasks.items():
        if task.get("state") in ("running", "done") and not prerequisites_met(name):
            raise ValueError(f"Unmet prerequisite for {name}")

    launch = {}
    # Give constrained jobs first pick so flexible jobs can use the remaining route.
    for name in sorted(ready, key=lambda key: len(ready[key][0])):
        routes, reads, writes = ready[name]
        if single_thread:
            waiting[name] = "single thread"
        elif not routes:
            waiting[name] = "no eligible provider"
        elif not prerequisites_met(name):
            waiting[name] = "prerequisite"
        elif writers & (reads | writes) or readers & writes:
            waiting[name] = "shared resource"
        else:
            route = next((r for r in free if r in routes and free[r]), None)
            if not route:
                waiting[name] = "capacity"
                continue
            free[route] -= 1
            readers.update(reads)
            writers.update(writes)
            launch[name] = {"route": route, "independent": "verify" in tasks[name]}
    # Native calls can block the parent, so start asynchronous T3 launches first.
    ordered = dict(sorted(launch.items(), key=lambda item: item[1]["route"] != "t3"))
    return {"launch": ordered, "waiting": waiting}


if __name__ == "__main__":
    try:
        print(json.dumps(plan(**json.load(sys.stdin))))
    except (ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Cannot plan dispatch: {exc}")

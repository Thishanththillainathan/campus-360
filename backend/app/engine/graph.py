from collections import defaultdict, deque

from app.engine.types import PrerequisiteEdge


class CycleDetectedError(ValueError):
    """Raised when skill prerequisites contain one or more directed cycles."""


def validate_acyclic_and_depths(
    skill_slugs: set[str],
    edges: list[PrerequisiteEdge],
) -> dict[str, int]:
    """
    Validate that prerequisite edges form a DAG over `skill_slugs` and return
    each skill's topological depth (0 = no prerequisites, 1+ = max(prereq depth) + 1).
    Raises CycleDetectedError loudly on any cycle or unknown skill reference.
    """
    for edge in edges:
        if edge.skill_slug not in skill_slugs:
            raise ValueError(f"Unknown skill in prerequisite edge: {edge.skill_slug}")
        if edge.prerequisite_slug not in skill_slugs:
            raise ValueError(
                f"Unknown prerequisite skill in edge: {edge.prerequisite_slug}"
            )
        if edge.skill_slug == edge.prerequisite_slug:
            raise CycleDetectedError(
                f"Self-dependency detected on skill '{edge.skill_slug}'"
            )

    in_degree: dict[str, int] = {slug: 0 for slug in skill_slugs}
    dependents: dict[str, list[str]] = defaultdict(list)

    seen_pairs: set[tuple[str, str]] = set()
    for edge in edges:
        pair = (edge.prerequisite_slug, edge.skill_slug)
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        dependents[edge.prerequisite_slug].append(edge.skill_slug)
        in_degree[edge.skill_slug] += 1

    queue: deque[str] = deque(sorted(slug for slug, deg in in_degree.items() if deg == 0))
    depths: dict[str, int] = {slug: 0 for slug in queue}
    visited_count = 0

    while queue:
        current = queue.popleft()
        visited_count += 1
        current_depth = depths[current]
        for nxt in sorted(dependents[current]):
            depths[nxt] = max(depths.get(nxt, 0), current_depth + 1)
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if visited_count != len(skill_slugs):
        cyclic = sorted(slug for slug, deg in in_degree.items() if deg > 0)
        raise CycleDetectedError(
            f"Prerequisite graph contains a cycle involving: {', '.join(cyclic)}"
        )

    return depths


def count_all_downstream_dependents(
    skill_slugs: set[str],
    edges: list[PrerequisiteEdge],
) -> dict[str, int]:
    """
    Count unique downstream competencies that directly or transitively depend on each skill.
    """
    validate_acyclic_and_depths(skill_slugs, edges)
    direct_dependents: dict[str, list[str]] = defaultdict(list)
    for edge in edges:
        direct_dependents[edge.prerequisite_slug].append(edge.skill_slug)

    counts: dict[str, int] = {}
    for slug in skill_slugs:
        visited: set[str] = set()
        stack = list(direct_dependents[slug])
        while stack:
            node = stack.pop()
            if node not in visited:
                visited.add(node)
                stack.extend(direct_dependents[node])
        counts[slug] = len(visited)
    return counts

"""표준 정렬 API나 그래프 라이브러리 없이 구현한 정렬·탐색 알고리즘."""

from collections import deque
from typing import Callable, Mapping, Sequence, TypeVar


T = TypeVar("T")
K = TypeVar("K")


def merge_sort(items: Sequence[T], key: Callable[[T], K]) -> list[T]:
    """키를 한 번씩 계산하는 안정 병합 정렬. 시간 O(n log n), 공간 O(n)."""
    source = [(key(item), item) for item in items]
    target = list(source)
    width = 1
    size = len(source)
    while width < size:
        for start in range(0, size, width * 2):
            middle = min(start + width, size)
            end = min(start + width * 2, size)
            left, right = start, middle
            for output in range(start, end):
                # 같은 키면 왼쪽 원소를 먼저 선택해 기존 순서를 보존한다.
                if left < middle and (right >= end or source[left][0] <= source[right][0]):
                    target[output] = source[left]
                    left += 1
                else:
                    target[output] = source[right]
                    right += 1
        source, target = target, source
        width *= 2
    return [item for _, item in source]


def topological_order(parents: Mapping[str, Sequence[str]]) -> list[str]:
    """Kahn 알고리즘으로 모든 부모가 먼저 나오는 순서를 구한다. O(V + E)."""
    children: dict[str, list[str]] = {node: [] for node in parents}
    indegree = {node: len(previous) for node, previous in parents.items()}
    for node, previous in parents.items():
        for parent in previous:
            children[parent].append(node)
    ready = deque(node for node in parents if indegree[node] == 0)
    result = []
    while ready:
        node = ready.popleft()
        result.append(node)
        for child in children[node]:
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
    if len(result) != len(parents):
        raise ValueError("Cycle detected")
    return result


def shortest_path(
    adjacency: Mapping[str, Sequence[str]], start: str, goal: str
) -> list[str] | None:
    """무방향 BFS 거리 + 사전순 선택으로 최단 경로를 구한다. O(V + E)."""
    # 목적지에서의 거리를 알면 최단 경로에 속하는 다음 노드만 선택할 수 있다.
    distances = {goal: 0}
    queue = deque([goal])
    while queue:
        node = queue.popleft()
        for neighbor in adjacency[node]:
            if neighbor not in distances:
                distances[neighbor] = distances[node] + 1
                queue.append(neighbor)
    if start not in distances:
        return None

    path = [start]
    current = start
    while current != goal:
        best = None
        for neighbor in adjacency[current]:
            if distances.get(neighbor) == distances[current] - 1:
                # 해시가 다른 해시의 접두사인 경우에도 '->' 포함 문자열을 비교한다.
                # 마지막 단계는 목적지만 후보가 되므로 구분자 유무가 무관하다.
                if best is None or neighbor + "->" < best + "->":
                    best = neighbor
        assert best is not None  # 거리가 양수인 노드에는 거리-1인 이웃이 존재한다.
        path.append(best)
        current = best
    return path


def ancestors(parents: Mapping[str, Sequence[str]], start: str) -> list[str]:
    """반복형 DFS로 자신을 제외한 모든 조상을 중복 없이 반환한다."""
    visited = {start}
    stack = list(reversed(parents[start]))
    result = []
    while stack:
        node = stack.pop()
        if node in visited:
            continue
        visited.add(node)
        result.append(node)
        stack.extend(reversed(parents[node]))
    return result

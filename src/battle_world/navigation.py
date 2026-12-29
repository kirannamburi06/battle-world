"""Four-way A* over the same tiles the renderer receives."""

from heapq import heappop, heappush

from .landscape import SIZE, Landscape
from .world import Position


def route(terrain: Landscape, start: Position, goal: Position, occupied=()):
    if not terrain.walkable(start) or not terrain.walkable(goal):
        return None
    blocked = {p.y * SIZE + p.x for p in occupied}
    source = start.y * SIZE + start.x
    target = goal.y * SIZE + goal.x
    if target in blocked:
        return None
    frontier = [(0, 0, source)]
    cost = {source: 0}
    parent = {}
    while frontier:
        _, negative_steps, current = heappop(frontier)
        if -negative_steps != cost[current]:
            continue
        if current == target:
            path = []
            while current != source:
                path.append(Position(current % SIZE, current // SIZE))
                current = parent[current]
            return path[::-1]
        col = current % SIZE
        steps = cost[current] + 1
        for neighbor in (current - SIZE, current + SIZE, current - 1, current + 1):
            if (
                not 0 <= neighbor < SIZE * SIZE
                or terrain.walls[neighbor]
                or neighbor in blocked
            ):
                continue
            if abs(neighbor % SIZE - col) > 1 or steps >= cost.get(
                neighbor, SIZE * SIZE
            ):
                continue
            parent[neighbor] = current
            cost[neighbor] = steps
            remaining = abs(goal.x - neighbor % SIZE) + abs(goal.y - neighbor // SIZE)
            heappush(frontier, (steps + remaining, -steps, neighbor))
    return None

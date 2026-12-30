"""Eight-way A* with clear corners and straightened grid paths."""

from heapq import heappop, heappush
from math import sqrt

from .landscape import SIZE, Landscape
from .world import Position

DIAGONAL = sqrt(2)
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


def octile(dx: int, dy: int) -> float:
    """Lower bound for nonnegative horizontal and vertical distances."""
    return max(dx, dy) + (DIAGONAL - 1) * min(dx, dy)


def footprint(a: Position, b: Position) -> set[Position]:
    """All cells needed by one edge, including both flanks of a diagonal."""
    return {a, b, Position(a.x, b.y), Position(b.x, a.y)}


def can_step(terrain: Landscape, a: Position, b: Position, occupied=()) -> bool:
    if max(abs(a.x - b.x), abs(a.y - b.y)) != 1:
        return False
    return all(terrain.walkable(p) and p not in occupied for p in footprint(a, b))


def _line(terrain, start, end, occupied):
    """Sample a straight segment on the grid, checking every resulting edge."""
    dx, dy = end.x - start.x, end.y - start.y
    steps = max(abs(dx), abs(dy))
    previous = start
    line = []
    for i in range(1, steps + 1):
        point = Position(
            start.x + round(dx * i / steps), start.y + round(dy * i / steps)
        )
        if not can_step(terrain, previous, point, occupied):
            return None
        line.append(point)
        previous = point
    return line


def smooth_path(terrain, start, path, occupied=()):
    """Spread turns along clear runs without increasing the A* travel cost."""
    if len(path) < 3:
        return path
    points = [start, *path]
    result = []
    anchor = 0
    while anchor < len(path):
        # Limit lookahead to bound work along convoluted shorelines.
        end = min(anchor + 32, len(path))
        while end > anchor + 1:
            line = _line(terrain, points[anchor], points[end], occupied)
            if line is not None:
                break
            end -= 1
        if end == anchor + 1:
            result.append(points[end])
        else:
            result.extend(line)
        anchor = end
    return result


def route(terrain: Landscape, start: Position, goal: Position, occupied=()):
    """Return adjacent destinations excluding start, or None if unreachable."""
    occupied = set(occupied) - {start}
    if not terrain.walkable(start) or not terrain.walkable(goal) or goal in occupied:
        return None
    blocked = {p.y * SIZE + p.x for p in occupied}
    source = start.y * SIZE + start.x
    target = goal.y * SIZE + goal.x
    frontier = [(0, 0, source)]
    cost = {source: 0.0}
    parent = {}
    walls = terrain.walls
    while frontier:
        _, negative_distance, current = heappop(frontier)
        if -negative_distance != cost[current]:
            continue
        if current == target:
            path = []
            while current != source:
                path.append(Position(current % SIZE, current // SIZE))
                current = parent[current]
            return smooth_path(terrain, start, path[::-1], occupied)
        x, y = current % SIZE, current // SIZE
        for dx, dy in DIRECTIONS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < SIZE and 0 <= ny < SIZE):
                continue
            neighbor = ny * SIZE + nx
            if walls[neighbor] or neighbor in blocked:
                continue
            if dx and dy:
                # The two orthogonal cells must both be free.
                side_x, side_y = current + dx, current + dy * SIZE
                if (
                    walls[side_x]
                    or walls[side_y]
                    or side_x in blocked
                    or side_y in blocked
                ):
                    continue
                length = DIAGONAL
            else:
                length = 1
            distance = cost[current] + length
            if distance + 1e-10 >= cost.get(neighbor, float("inf")):
                continue
            parent[neighbor] = current
            cost[neighbor] = distance
            remaining = octile(abs(goal.x - nx), abs(goal.y - ny))
            heappush(frontier, (distance + remaining, -distance, neighbor))
    return None

"""Grid coordinates start at the northwest corner. East is +x, south is +y."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Position:
    x: int
    y: int

    def __post_init__(self):
        if type(self.x) is not int or type(self.y) is not int:
            raise TypeError("Coordinates must be integers")


@dataclass(frozen=True, slots=True)
class World:
    width: int
    height: int

    def __post_init__(self):
        if type(self.width) is not int or type(self.height) is not int:
            raise TypeError("World dimensions must be integers")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("World dimensions must be positive")

    def contains(self, point: Position) -> bool:
        return 0 <= point.x < self.width and 0 <= point.y < self.height

    def position(self, x: int, y: int) -> Position:
        point = Position(x, y)
        if not self.contains(point):
            raise ValueError(
                f"{point} is outside the {self.width} by {self.height} world"
            )
        return point

    def move(self, point: Position, dx: int, dy: int) -> Position:
        """Reject invalid movement instead of silently wrapping across the map."""
        if not self.contains(point):
            raise ValueError("Starting position is outside the world")
        offset = Position(dx, dy)
        return self.position(point.x + offset.x, point.y + offset.y)


WORLD = World(width=512, height=512)

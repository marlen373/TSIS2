import pygame
from collections import deque


class FloodFill:
    def fill(self, surface, pos, new_color):
        x, y = pos
        w, h = surface.get_size()

        if not (0 <= x < w and 0 <= y < h):
            return

        old_color = surface.get_at((x, y))[:3]
        new_rgb = new_color[:3]

        if old_color == new_rgb:
            return

        queue = deque([(x, y)])
        visited = {(x, y)}

        while queue:
            cx, cy = queue.popleft()
            surface.set_at((cx, cy), new_color)

            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = cx + dx, cy + dy
                if (
                    0 <= nx < w
                    and 0 <= ny < h
                    and (nx, ny) not in visited
                    and surface.get_at((nx, ny))[:3] == old_color
                ):
                    visited.add((nx, ny))
                    queue.append((nx, ny))


def draw_shape_preview(target, tool, start, end, color, size):
    sx, sy = start
    ex, ey = end

    if tool == "line":
        pygame.draw.line(target, color, start, end, size)

    elif tool == "rect":
        x = min(sx, ex)
        y = min(sy, ey)
        w = abs(ex - sx)
        h = abs(ey - sy)
        if w > 0 and h > 0:
            pygame.draw.rect(target, color, (x, y, w, h), size)

    elif tool == "circle":
        cx = (sx + ex) // 2
        cy = (sy + ey) // 2
        r = max(abs(ex - sx), abs(ey - sy)) // 2
        if r > 0:
            pygame.draw.circle(target, color, (cx, cy), r, size)
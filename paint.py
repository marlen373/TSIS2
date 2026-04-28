import sys
import datetime
import pygame
from tools import FloodFill, draw_shape_preview

SCREEN_W, SCREEN_H = 1200, 720
TOOLBAR_H = 64
CANVAS_Y = TOOLBAR_H
CANVAS_W = SCREEN_W
CANVAS_H = SCREEN_H - TOOLBAR_H
FPS = 60

WHITE      = (255, 255, 255)
BLACK      = (0, 0, 0)
DARK_GRAY  = (80, 80, 80)
LIGHT_GRAY = (210, 210, 210)
TOOLBAR_BG = (48, 48, 56)
BTN_ACTIVE = (100, 140, 220)
BTN_HOVER  = (70, 70, 90)
BTN_NORMAL = (60, 60, 72)

PALETTE = [
    (0, 0, 0),     (255, 255, 255), (192, 192, 192), (128, 128, 128),
    (255, 0, 0),   (128, 0, 0),     (255, 165, 0),   (139, 69, 19),
    (255, 255, 0), (128, 128, 0),   (0, 200, 0),     (0, 100, 0),
    (0, 200, 200), (0, 0, 255),     (0, 0, 128),     (148, 0, 211),
]

TOOLS        = ["pencil", "line", "rect", "circle", "eraser", "fill", "text"]
TOOL_ICONS   = ["P", "L", "R", "C", "E", "F", "T"]
BRUSH_SIZES  = [2, 5, 10]
BRUSH_LABELS = ["1:S", "2:M", "3:L"]


def make_font(size):
    for name in ("Segoe UI", "Arial", "DejaVu Sans", None):
        try:
            return pygame.font.SysFont(name, size)
        except Exception:
            pass
    return pygame.font.Font(None, size)


def rounded_rect(surf, color, rect, radius=6, border=0, border_color=BLACK):
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surf, border_color, rect, border, border_radius=radius)


def center_text(surf, text, font, color, rect):
    ts = font.render(text, True, color)
    x = rect[0] + (rect[2] - ts.get_width()) // 2
    y = rect[1] + (rect[3] - ts.get_height()) // 2
    surf.blit(ts, (x, y))


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Paint")
    clock = pygame.time.Clock()

    font_ui   = make_font(14)
    font_text = make_font(20)

    canvas = pygame.Surface((CANVAS_W, CANVAS_H))
    canvas.fill(WHITE)

    filler = FloodFill()

    cur_tool     = "pencil"
    cur_size_idx = 1
    cur_color    = BLACK

    drawing   = False
    start_pos = (0, 0)
    last_pos  = (0, 0)

    text_active  = False
    text_pos     = (0, 0)
    text_content = ""

    notif_msg   = ""
    notif_until = 0

    def build_toolbar_rects():
        rects = {}
        x = 8

        tool_rects = []
        for _ in TOOLS:
            tool_rects.append((x, 8, 44, 48))
            x += 48
        rects["tools"] = tool_rects

        x += 10
        rects["sep1"] = x
        x += 10

        size_rects = []
        for _ in BRUSH_SIZES:
            size_rects.append((x, 8, 52, 48))
            x += 56
        rects["sizes"] = size_rects

        x += 10
        rects["sep2"] = x
        x += 10

        swatch_rects = []
        sw, sh = 24, 22
        for i in range(len(PALETTE)):
            col = i % 8
            row = i // 8
            swatch_rects.append((x + col * (sw + 2), 8 + row * (sh + 4), sw, sh))
        rects["palette"] = swatch_rects

        x += 8 * (sw + 2) + 12
        rects["sep3"] = x
        x += 10
        rects["active_color"] = (x, 8, 46, 48)

        return rects

    TR = build_toolbar_rects()

    def brush_size():
        return BRUSH_SIZES[cur_size_idx]

    def canvas_coords(mx, my):
        return mx, my - CANVAS_Y

    def in_canvas(mx, my):
        return 0 <= mx < CANVAS_W and CANVAS_Y <= my < SCREEN_H

    def draw_toolbar():
        pygame.draw.rect(screen, TOOLBAR_BG, (0, 0, SCREEN_W, TOOLBAR_H))
        mx, my = pygame.mouse.get_pos()

        for i, (rect, icon) in enumerate(zip(TR["tools"], TOOL_ICONS)):
            active = TOOLS[i] == cur_tool
            hover  = rect[0] <= mx < rect[0] + rect[2] and rect[1] <= my < rect[1] + rect[3] and my < TOOLBAR_H
            bg = BTN_ACTIVE if active else (BTN_HOVER if hover else BTN_NORMAL)
            rounded_rect(screen, bg, rect, radius=7,
                         border=2, border_color=(180, 200, 255) if active else DARK_GRAY)
            center_text(screen, icon, font_ui, WHITE, rect)

        for sep_key in ("sep1", "sep2", "sep3"):
            sx = TR[sep_key]
            pygame.draw.line(screen, DARK_GRAY, (sx, 8), (sx, TOOLBAR_H - 8), 1)

        for i, (rect, label) in enumerate(zip(TR["sizes"], BRUSH_LABELS)):
            active = i == cur_size_idx
            hover  = rect[0] <= mx < rect[0] + rect[2] and rect[1] <= my < rect[1] + rect[3] and my < TOOLBAR_H
            bg = BTN_ACTIVE if active else (BTN_HOVER if hover else BTN_NORMAL)
            rounded_rect(screen, bg, rect, radius=7,
                         border=2, border_color=(180, 200, 255) if active else DARK_GRAY)
            center_text(screen, label, font_ui, WHITE, rect)
            r = BRUSH_SIZES[i] // 2 + 1
            pygame.draw.circle(screen, WHITE, (rect[0] + rect[2] // 2, rect[1] + rect[3] // 2 + 8), r)

        for i, (rect, color) in enumerate(zip(TR["palette"], PALETTE)):
            pygame.draw.rect(screen, color, rect)
            border_c = (255, 220, 0) if color == cur_color else DARK_GRAY
            bw = 2 if color == cur_color else 1
            pygame.draw.rect(screen, border_c, rect, bw)

        ar = TR["active_color"]
        pygame.draw.rect(screen, cur_color, ar, border_radius=5)
        pygame.draw.rect(screen, WHITE, ar, 2, border_radius=5)

    def handle_toolbar_click(mx, my):
        nonlocal cur_tool, cur_size_idx, cur_color, text_active, text_content, text_pos

        for i, rect in enumerate(TR["tools"]):
            if rect[0] <= mx < rect[0] + rect[2] and rect[1] <= my < rect[1] + rect[3]:
                if TOOLS[i] != "text":
                    text_active  = False
                    text_content = ""
                cur_tool = TOOLS[i]
                return True

        for i, rect in enumerate(TR["sizes"]):
            if rect[0] <= mx < rect[0] + rect[2] and rect[1] <= my < rect[1] + rect[3]:
                cur_size_idx = i
                return True

        for i, rect in enumerate(TR["palette"]):
            if rect[0] <= mx < rect[0] + rect[2] and rect[1] <= my < rect[1] + rect[3]:
                cur_color = PALETTE[i]
                return True

        return False

    def notify(msg, ms=2500):
        nonlocal notif_msg, notif_until
        notif_msg   = msg
        notif_until = pygame.time.get_ticks() + ms

    def commit_text():
        nonlocal text_active, text_content, text_pos
        if text_content.strip():
            ts = font_text.render(text_content, True, cur_color)
            canvas.blit(ts, text_pos)
        text_active  = False
        text_content = ""

    running = True
    while running:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if text_active:
                    if event.key == pygame.K_RETURN:
                        commit_text()
                    elif event.key == pygame.K_ESCAPE:
                        text_active  = False
                        text_content = ""
                    elif event.key == pygame.K_BACKSPACE:
                        text_content = text_content[:-1]
                    elif event.unicode and event.unicode.isprintable():
                        text_content += event.unicode
                    continue

                if event.key == pygame.K_1:
                    cur_size_idx = 0
                elif event.key == pygame.K_2:
                    cur_size_idx = 1
                elif event.key == pygame.K_3:
                    cur_size_idx = 2
                elif event.key == pygame.K_s and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    fn = f"canvas_{ts}.png"
                    pygame.image.save(canvas, fn)
                    notify(f"Saved: {fn}")

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos

                if my < TOOLBAR_H:
                    handle_toolbar_click(mx, my)
                elif in_canvas(mx, my):
                    cx, cy = canvas_coords(mx, my)

                    if cur_tool == "fill":
                        filler.fill(canvas, (cx, cy), cur_color)

                    elif cur_tool == "text":
                        if text_active:
                            commit_text()
                        text_active  = True
                        text_pos     = (cx, cy)
                        text_content = ""

                    else:
                        drawing   = True
                        start_pos = (cx, cy)
                        last_pos  = (cx, cy)
                        if cur_tool in ("pencil", "eraser"):
                            c = WHITE if cur_tool == "eraser" else cur_color
                            pygame.draw.circle(canvas, c, (cx, cy), brush_size() // 2 + 1)

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if drawing:
                    mx, my = event.pos
                    cx, cy = canvas_coords(mx, my)
                    if cur_tool in ("line", "rect", "circle"):
                        draw_shape_preview(canvas, cur_tool, start_pos, (cx, cy),
                                           cur_color, brush_size())
                    drawing = False

            elif event.type == pygame.MOUSEMOTION:
                if drawing and cur_tool in ("pencil", "eraser"):
                    mx, my = event.pos
                    cx, cy = canvas_coords(mx, my)
                    c = WHITE if cur_tool == "eraser" else cur_color
                    pygame.draw.line(canvas, c, last_pos, (cx, cy), brush_size())
                    last_pos = (cx, cy)

        screen.fill(LIGHT_GRAY)

        if drawing and cur_tool in ("line", "rect", "circle"):
            preview = canvas.copy()
            mx, my = pygame.mouse.get_pos()
            cx, cy = canvas_coords(mx, my)
            draw_shape_preview(preview, cur_tool, start_pos, (cx, cy),
                               cur_color, brush_size())
            screen.blit(preview, (0, CANVAS_Y))
        else:
            screen.blit(canvas, (0, CANVAS_Y))

        if text_active:
            display = text_content + "|"
            ts = font_text.render(display, True, cur_color)
            screen.blit(ts, (text_pos[0], text_pos[1] + CANVAS_Y))

        draw_toolbar()

        if notif_msg and pygame.time.get_ticks() < notif_until:
            notif_surf = font_ui.render(notif_msg, True, WHITE)
            nw = notif_surf.get_width() + 20
            nh = notif_surf.get_height() + 10
            nx = SCREEN_W - nw - 10
            ny = TOOLBAR_H + 10
            pygame.draw.rect(screen, (30, 130, 60), (nx, ny, nw, nh), border_radius=6)
            screen.blit(notif_surf, (nx + 10, ny + 5))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
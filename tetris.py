#!/usr/bin/env python3
"""俄罗斯方块 - Tetris"""

import random
import sys

import pygame

# 常量
CELL_SIZE = 30
COLS = 10
ROWS = 20
BOARD_WIDTH = COLS * CELL_SIZE
BOARD_HEIGHT = ROWS * CELL_SIZE
SIDEBAR_WIDTH = 200
SCREEN_WIDTH = BOARD_WIDTH + SIDEBAR_WIDTH
SCREEN_HEIGHT = BOARD_HEIGHT
FPS = 60

# 颜色
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (40, 40, 40)
DARK_GRAY = (25, 25, 25)
GRID_COLOR = (50, 50, 50)
TEXT_COLOR = (220, 220, 220)

COLORS = {
    "I": (0, 240, 240),
    "O": (240, 240, 0),
    "T": (160, 0, 240),
    "S": (0, 240, 0),
    "Z": (240, 0, 0),
    "J": (0, 0, 240),
    "L": (240, 160, 0),
}

# 七种方块形状 (相对坐标)
SHAPES = {
    "I": [[(-1, 0), (0, 0), (1, 0), (2, 0)]],
    "O": [[(0, 0), (1, 0), (0, 1), (1, 1)]],
    "T": [
        [(0, 0), (-1, 0), (1, 0), (0, 1)],
        [(0, 0), (0, -1), (0, 1), (1, 0)],
        [(0, 0), (-1, 0), (1, 0), (0, -1)],
        [(0, 0), (0, -1), (0, 1), (-1, 0)],
    ],
    "S": [
        [(0, 0), (1, 0), (0, 1), (-1, 1)],
        [(0, 0), (0, -1), (1, 0), (1, 1)],
    ],
    "Z": [
        [(0, 0), (-1, 0), (0, 1), (1, 1)],
        [(0, 0), (1, -1), (1, 0), (0, 1)],
    ],
    "J": [
        [(0, 0), (-1, 0), (1, 0), (-1, 1)],
        [(0, 0), (0, -1), (0, 1), (1, 1)],
        [(0, 0), (-1, 0), (1, 0), (1, -1)],
        [(0, 0), (0, -1), (0, 1), (-1, -1)],
    ],
    "L": [
        [(0, 0), (-1, 0), (1, 0), (1, 1)],
        [(0, 0), (0, -1), (0, 1), (1, -1)],
        [(0, 0), (-1, 0), (1, 0), (-1, -1)],
        [(0, 0), (0, -1), (0, 1), (1, 1)],
    ],
}

# 7-bag 随机序列
BAG = list(SHAPES.keys())


def create_empty_board():
    return [[None for _ in range(COLS)] for _ in range(ROWS)]


def get_cells(piece_type, rotation, x, y):
    """获取方块占用的格子坐标"""
    shape = SHAPES[piece_type][rotation % len(SHAPES[piece_type])]
    return [(x + dx, y + dy) for dx, dy in shape]


def is_valid(board, piece_type, rotation, x, y):
    """检查位置是否合法"""
    for cx, cy in get_cells(piece_type, rotation, x, y):
        if cx < 0 or cx >= COLS or cy >= ROWS:
            return False
        if cy >= 0 and board[cy][cx] is not None:
            return False
    return True


def lock_piece(board, piece_type, rotation, x, y):
    """将方块固定到棋盘上"""
    for cx, cy in get_cells(piece_type, rotation, x, y):
        if cy >= 0:
            board[cy][cx] = piece_type


def clear_lines(board):
    """消除满行，返回消除行数"""
    new_board = [row for row in board if any(cell is None for cell in row)]
    cleared = ROWS - len(new_board)
    for _ in range(cleared):
        new_board.insert(0, [None for _ in range(COLS)])
    return new_board, cleared


def get_ghost_y(board, piece_type, rotation, x, y):
    """计算方块落底位置"""
    ghost_y = y
    while is_valid(board, piece_type, rotation, x, ghost_y + 1):
        ghost_y += 1
    return ghost_y


class PieceBag:
    """7-bag 随机生成器"""

    def __init__(self):
        self.queue = []
        self._refill()

    def _refill(self):
        bag = BAG.copy()
        random.shuffle(bag)
        self.queue.extend(bag)

    def next(self):
        if len(self.queue) < 4:
            self._refill()
        return self.queue.pop(0)

    def peek(self, n=3):
        while len(self.queue) < n:
            self._refill()
        return self.queue[:n]


class TetrisGame:
    def __init__(self):
        self.board = create_empty_board()
        self.bag = PieceBag()
        self.current = self.bag.next()
        self.next_pieces = self.bag.peek(3)
        self.rotation = 0
        self.x = COLS // 2
        self.y = -1
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.game_over = False
        self.paused = False
        self.fall_timer = 0
        self.fall_speed = 500  # 毫秒

    def reset(self):
        self.__init__()

    def get_fall_speed(self):
        return max(100, self.fall_speed - (self.level - 1) * 50)

    def spawn_piece(self):
        self.current = self.next_pieces[0]
        self.next_pieces = self.bag.peek(3)
        self.rotation = 0
        self.x = COLS // 2
        self.y = -1
        if not is_valid(self.board, self.current, self.rotation, self.x, self.y):
            self.game_over = True

    def move(self, dx, dy):
        if self.game_over or self.paused:
            return False
        if is_valid(self.board, self.current, self.rotation, self.x + dx, self.y + dy):
            self.x += dx
            self.y += dy
            return True
        return False

    def rotate(self, direction=1):
        if self.game_over or self.paused:
            return
        new_rot = (self.rotation + direction) % len(SHAPES[self.current])
        # 简易 wall kick
        for kick in [0, -1, 1, -2, 2]:
            if is_valid(self.board, self.current, new_rot, self.x + kick, self.y):
                self.rotation = new_rot
                self.x += kick
                return

    def hard_drop(self):
        if self.game_over or self.paused:
            return
        drop_distance = get_ghost_y(self.board, self.current, self.rotation, self.x, self.y) - self.y
        self.y += drop_distance
        self.score += drop_distance * 2
        self._lock_and_continue()

    def soft_drop(self):
        if self.game_over or self.paused:
            return
        if self.move(0, 1):
            self.score += 1

    def _lock_and_continue(self):
        lock_piece(self.board, self.current, self.rotation, self.x, self.y)
        self.board, cleared = clear_lines(self.board)
        if cleared:
            points = [0, 100, 300, 500, 800]
            self.score += points[min(cleared, 4)] * self.level
            self.lines_cleared += cleared
            self.level = self.lines_cleared // 10 + 1
        self.spawn_piece()

    def update(self, dt):
        if self.game_over or self.paused:
            return
        self.fall_timer += dt
        if self.fall_timer >= self.get_fall_speed():
            self.fall_timer = 0
            if not self.move(0, 1):
                self._lock_and_continue()

    def handle_key(self, key):
        if key == pygame.K_r:
            self.reset()
            return
        if key == pygame.K_p:
            if not self.game_over:
                self.paused = not self.paused
            return
        if self.game_over or self.paused:
            return

        if key == pygame.K_LEFT:
            self.move(-1, 0)
        elif key == pygame.K_RIGHT:
            self.move(1, 0)
        elif key == pygame.K_DOWN:
            self.soft_drop()
        elif key == pygame.K_UP:
            self.rotate(1)
        elif key == pygame.K_z:
            self.rotate(-1)
        elif key == pygame.K_SPACE:
            self.hard_drop()


def draw_cell(surface, x, y, color, size=CELL_SIZE):
    rect = pygame.Rect(x * size, y * size, size, size)
    pygame.draw.rect(surface, color, rect)
    pygame.draw.rect(surface, WHITE, rect, 1)


def draw_board(surface, board, current_piece=None, rotation=0, px=0, py=0):
    # 背景
    pygame.draw.rect(surface, DARK_GRAY, (0, 0, BOARD_WIDTH, BOARD_HEIGHT))

    # 网格
    for row in range(ROWS):
        for col in range(COLS):
            pygame.draw.rect(
                surface,
                GRID_COLOR,
                (col * CELL_SIZE, row * CELL_SIZE, CELL_SIZE, CELL_SIZE),
                1,
            )

    # 已固定的方块
    for row in range(ROWS):
        for col in range(COLS):
            if board[row][col]:
                draw_cell(surface, col, row, COLORS[board[row][col]])

    # 当前方块
    if current_piece and not py < -1:
        ghost_y = get_ghost_y(board, current_piece, rotation, px, py)
        for cx, cy in get_cells(current_piece, rotation, px, ghost_y):
            if cy >= 0:
                rect = pygame.Rect(cx * CELL_SIZE, cy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                ghost_color = tuple(c // 3 for c in COLORS[current_piece])
                pygame.draw.rect(surface, ghost_color, rect, 2)

        for cx, cy in get_cells(current_piece, rotation, px, py):
            if cy >= 0:
                draw_cell(surface, cx, cy, COLORS[current_piece])


def draw_sidebar(surface, game, font, small_font):
    sidebar_x = BOARD_WIDTH
    pygame.draw.rect(surface, GRAY, (sidebar_x, 0, SIDEBAR_WIDTH, SCREEN_HEIGHT))

    y_offset = 30
    title = font.render("俄罗斯方块", True, TEXT_COLOR)
    surface.blit(title, (sidebar_x + 20, y_offset))
    y_offset += 50

    labels = [
        ("分数", str(game.score)),
        ("等级", str(game.level)),
        ("消行", str(game.lines_cleared)),
    ]
    for label, value in labels:
        text = small_font.render(f"{label}: {value}", True, TEXT_COLOR)
        surface.blit(text, (sidebar_x + 20, y_offset))
        y_offset += 35

    y_offset += 20
    next_text = small_font.render("下一个:", True, TEXT_COLOR)
    surface.blit(next_text, (sidebar_x + 20, y_offset))
    y_offset += 30

    preview_size = 20
    for i, piece_type in enumerate(game.next_pieces[:3]):
        shape = SHAPES[piece_type][0]
        for dx, dy in shape:
            rect = pygame.Rect(
                sidebar_x + 40 + dx * preview_size,
                y_offset + dy * preview_size,
                preview_size,
                preview_size,
            )
            pygame.draw.rect(surface, COLORS[piece_type], rect)
            pygame.draw.rect(surface, WHITE, rect, 1)
        y_offset += 80

    y_offset = SCREEN_HEIGHT - 180
    controls = [
        "操作说明:",
        "← → 移动",
        "↑ 旋转",
        "Z 反向旋转",
        "↓ 软降",
        "空格 硬降",
        "P 暂停",
        "R 重新开始",
    ]
    for line in controls:
        text = small_font.render(line, True, TEXT_COLOR)
        surface.blit(text, (sidebar_x + 20, y_offset))
        y_offset += 22


def draw_overlay(surface, message, font):
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))

    text = font.render(message, True, WHITE)
    rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    surface.blit(text, rect)


def main():
    pygame.init()
    pygame.display.set_caption("俄罗斯方块 Tetris")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("pingfang sc, microsoft yahei, simhei, sans-serif", 28)
    small_font = pygame.font.SysFont("pingfang sc, microsoft yahei, simhei, sans-serif", 18)

    game = TetrisGame()

    running = True
    while running:
        dt = clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                game.handle_key(event.key)

        game.update(dt)

        screen.fill(BLACK)
        draw_board(screen, game.board, game.current, game.rotation, game.x, game.y)
        draw_sidebar(screen, game, font, small_font)

        if game.paused:
            draw_overlay(screen, "暂停 - 按 P 继续", font)
        elif game.game_over:
            draw_overlay(screen, "游戏结束 - 按 R 重新开始", font)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()

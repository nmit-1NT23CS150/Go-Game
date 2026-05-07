import random
import tkinter as tk
from tkinter import ttk


EMPTY = 0
BLACK = 1
WHITE = 2


class GoGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Go: Player vs Agent")
        self.root.minsize(760, 560)

        self.size_var = tk.IntVar(value=9)
        self.difficulty_var = tk.StringVar(value="Medium")
        self.board_size = self.size_var.get()
        self.board = self.make_board()
        self.previous_board_key = ""
        self.turn = BLACK
        self.black_captures = 0
        self.white_captures = 0
        self.consecutive_passes = 0
        self.game_over = False
        self.hover = None

        self.build_ui()
        self.new_game()

    def build_ui(self):
        self.root.configure(bg="#f3efe3")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        top = tk.Frame(self.root, bg="#f3efe3", padx=16, pady=12)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(2, weight=1)

        title = tk.Label(
            top,
            text="Go",
            bg="#f3efe3",
            fg="#1b2430",
            font=("Segoe UI", 30, "bold"),
        )
        title.grid(row=0, column=0, sticky="w", padx=(0, 18))

        self.add_labeled_combo(
            top,
            "Board",
            self.size_var,
            [5, 7, 9, 13, 19],
            row=0,
            column=1,
        )
        self.add_labeled_combo(
            top,
            "Difficulty",
            self.difficulty_var,
            ["Easy", "Medium", "Hard"],
            row=0,
            column=2,
        )

        new_button = ttk.Button(top, text="New Game", command=self.new_game)
        new_button.grid(row=0, column=3, padx=(10, 4), sticky="e")

        pass_button = ttk.Button(top, text="Pass", command=self.player_pass)
        pass_button.grid(row=0, column=4, padx=(4, 0), sticky="e")

        main = tk.Frame(self.root, bg="#f3efe3", padx=16, pady=0)
        main.grid(row=1, column=0, sticky="nsew", pady=(0, 16))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            main,
            width=560,
            height=560,
            bg="#d9a957",
            highlightthickness=0,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", self.on_leave)
        self.canvas.bind("<Configure>", lambda _event: self.draw_board())

        side = tk.Frame(main, bg="#fff8eb", padx=14, pady=14)
        side.grid(row=0, column=1, sticky="ns", padx=(16, 0))
        side.columnconfigure(0, weight=1)

        self.status_label = tk.Label(
            side,
            text="Your turn",
            bg="#fff8eb",
            fg="#174f49",
            font=("Segoe UI", 16, "bold"),
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="ew")

        self.score_label = tk.Label(
            side,
            text="",
            bg="#fff8eb",
            fg="#25303b",
            font=("Segoe UI", 12),
            justify="left",
            anchor="w",
        )
        self.score_label.grid(row=1, column=0, sticky="ew", pady=(14, 12))

        self.message_label = tk.Label(
            side,
            text="",
            width=24,
            bg="#fff8eb",
            fg="#5d6570",
            font=("Segoe UI", 10),
            justify="left",
            anchor="nw",
            wraplength=220,
        )
        self.message_label.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        self.log_box = tk.Listbox(
            side,
            width=28,
            height=18,
            bg="#fbf4e8",
            fg="#25303b",
            borderwidth=1,
            relief="solid",
            activestyle="none",
        )
        self.log_box.grid(row=3, column=0, sticky="nsew")
        side.rowconfigure(3, weight=1)

    def add_labeled_combo(self, parent, text, variable, values, row, column):
        frame = tk.Frame(parent, bg="#f3efe3")
        frame.grid(row=row, column=column, sticky="w", padx=(0, 10))

        label = tk.Label(
            frame,
            text=text,
            bg="#f3efe3",
            fg="#596474",
            font=("Segoe UI", 9, "bold"),
        )
        label.grid(row=0, column=0, sticky="w")

        combo = ttk.Combobox(
            frame,
            textvariable=variable,
            values=values,
            width=10,
            state="readonly",
        )
        combo.grid(row=1, column=0, sticky="w")
        return combo

    def make_board(self):
        return [[EMPTY for _col in range(self.board_size)] for _row in range(self.board_size)]

    def new_game(self):
        self.board_size = int(self.size_var.get())
        self.board = self.make_board()
        self.previous_board_key = ""
        self.turn = BLACK
        self.black_captures = 0
        self.white_captures = 0
        self.consecutive_passes = 0
        self.game_over = False
        self.hover = None
        self.log_box.delete(0, tk.END)
        self.log(f"New {self.board_size} x {self.board_size} game.")
        self.update_status("Your turn", "Place a black stone on an empty point.")
        self.draw_board()

    def board_key(self, board):
        return "|".join("".join(str(cell) for cell in row) for row in board)

    def copy_board(self, board):
        return [row[:] for row in board]

    def on_board(self, row, col):
        return 0 <= row < self.board_size and 0 <= col < self.board_size

    def neighbors(self, row, col):
        candidates = ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1))
        return [(r, c) for r, c in candidates if self.on_board(r, c)]

    def group_at(self, board, row, col):
        color = board[row][col]
        stack = [(row, col)]
        visited = set()
        stones = []
        liberties = set()

        while stack:
            stone = stack.pop()
            if stone in visited:
                continue

            visited.add(stone)
            stones.append(stone)

            for nr, nc in self.neighbors(*stone):
                value = board[nr][nc]
                if value == EMPTY:
                    liberties.add((nr, nc))
                elif value == color:
                    stack.append((nr, nc))

        return stones, liberties

    def move_result(self, board, row, col, color):
        if self.game_over or not self.on_board(row, col) or board[row][col] != EMPTY:
            return None

        next_board = self.copy_board(board)
        opponent = BLACK if color == WHITE else WHITE
        captured = []
        next_board[row][col] = color

        for nr, nc in self.neighbors(row, col):
            if next_board[nr][nc] != opponent:
                continue

            enemy_stones, enemy_liberties = self.group_at(next_board, nr, nc)
            if not enemy_liberties:
                for sr, sc in enemy_stones:
                    next_board[sr][sc] = EMPTY
                    captured.append((sr, sc))

        own_stones, own_liberties = self.group_at(next_board, row, col)
        if not own_liberties:
            return None

        if len(captured) == 1 and self.board_key(next_board) == self.previous_board_key:
            return None

        return {
            "board": next_board,
            "captured": captured,
            "liberties": len(own_liberties),
            "group_size": len(own_stones),
        }

    def legal_moves(self, color, board=None):
        source = self.board if board is None else board
        moves = []

        for row in range(self.board_size):
            for col in range(self.board_size):
                result = self.move_result(source, row, col, color)
                if result:
                    moves.append((row, col, result))

        return moves

    def play_move(self, row, col, color):
        result = self.move_result(self.board, row, col, color)
        if not result:
            return False

        self.previous_board_key = self.board_key(self.board)
        self.board = result["board"]
        self.consecutive_passes = 0
        self.turn = WHITE if color == BLACK else BLACK

        if color == BLACK:
            self.black_captures += len(result["captured"])
            player_name = "You"
        else:
            self.white_captures += len(result["captured"])
            player_name = "Agent"

        captured_text = ""
        if result["captured"]:
            captured_text = f" and captured {len(result['captured'])}"

        self.log(f"{player_name} played {self.point_name(row, col)}{captured_text}.")
        self.refresh()
        return True

    def player_pass(self):
        if self.game_over or self.turn != BLACK:
            return
        self.pass_turn(BLACK)

    def pass_turn(self, color):
        self.previous_board_key = self.board_key(self.board)
        self.consecutive_passes += 1
        self.turn = WHITE if color == BLACK else BLACK
        self.log("You passed." if color == BLACK else "Agent passed.")

        if self.consecutive_passes >= 2:
            self.game_over = True
            self.log("Both players passed. Game over.")

        self.refresh()

        if not self.game_over and self.turn == WHITE:
            self.root.after(350, self.agent_turn)

    def on_click(self, event):
        if self.game_over or self.turn != BLACK:
            return

        point = self.event_to_point(event)
        if point is None:
            return

        row, col = point
        if self.play_move(row, col, BLACK):
            self.root.after(350, self.agent_turn)

    def agent_turn(self):
        if self.game_over or self.turn != WHITE:
            return

        self.update_status("Agent thinking", "White is choosing a move.")
        move = self.choose_agent_move()
        if move is None:
            self.pass_turn(WHITE)
            return

        row, col, _result = move
        self.play_move(row, col, WHITE)

    def choose_agent_move(self):
        moves = self.legal_moves(WHITE)
        if not moves:
            return None

        difficulty = self.difficulty_var.get().lower()
        if difficulty == "easy":
            return random.choice(moves)

        scored = [(self.score_move(move), move) for move in moves]
        scored.sort(key=lambda item: item[0], reverse=True)

        if difficulty == "medium":
            top_count = max(1, round(len(scored) * 0.22))
            return random.choice(scored[:top_count])[1]

        best_few = scored[: min(18, len(scored))]
        rescored = []
        for score, move in best_few:
            reply_capture = self.best_reply_capture(move[2]["board"], BLACK)
            rescored.append((score - reply_capture * 5, move))

        rescored.sort(key=lambda item: item[0], reverse=True)
        return rescored[0][1]

    def score_move(self, move):
        row, col, result = move
        score = random.random() * 0.2
        center = (self.board_size - 1) / 2
        center_distance = abs(row - center) + abs(col - center)

        score += len(result["captured"]) * 12
        score += result["liberties"] * 1.4
        score += result["group_size"] * 0.35
        score += max(0, self.board_size - center_distance) * 0.22

        if row in (0, self.board_size - 1) or col in (0, self.board_size - 1):
            score -= 0.9

        for nr, nc in self.neighbors(row, col):
            if self.board[nr][nc] == WHITE:
                score += 1.1
            elif self.board[nr][nc] == BLACK:
                _stones, liberties = self.group_at(self.board, nr, nc)
                if len(liberties) == 1:
                    score += 7
                elif len(liberties) == 2:
                    score += 2.2

        return score

    def best_reply_capture(self, board, color):
        best = 0
        for row in range(self.board_size):
            for col in range(self.board_size):
                result = self.move_result(board, row, col, color)
                if result:
                    best = max(best, len(result["captured"]))
        return best

    def estimate_score(self):
        black = self.black_captures
        white = self.white_captures
        visited = set()

        for row in range(self.board_size):
            for col in range(self.board_size):
                value = self.board[row][col]
                if value == BLACK:
                    black += 1
                elif value == WHITE:
                    white += 1
                elif (row, col) not in visited:
                    points, owner = self.collect_territory(row, col, visited)
                    if owner == BLACK:
                        black += points
                    elif owner == WHITE:
                        white += points

        return black, white

    def collect_territory(self, start_row, start_col, visited):
        stack = [(start_row, start_col)]
        borders = set()
        points = 0

        while stack:
            row, col = stack.pop()
            if (row, col) in visited:
                continue

            visited.add((row, col))
            points += 1

            for nr, nc in self.neighbors(row, col):
                value = self.board[nr][nc]
                if value == EMPTY:
                    stack.append((nr, nc))
                elif value in (BLACK, WHITE):
                    borders.add(value)

        owner = next(iter(borders)) if len(borders) == 1 else EMPTY
        return points, owner

    def refresh(self):
        black_score, white_score = self.estimate_score()
        score_text = (
            f"Player: {black_score}    Agent: {white_score}\n"
            f"Captured by you: {self.black_captures}\n"
            f"Captured by agent: {self.white_captures}"
        )
        self.score_label.config(text=score_text)

        if self.game_over:
            if black_score > white_score:
                self.update_status("You win", f"Final estimate: {black_score} to {white_score}.")
            elif white_score > black_score:
                self.update_status("Agent wins", f"Final estimate: {white_score} to {black_score}.")
            else:
                self.update_status("Draw", f"Final estimate: {black_score} to {white_score}.")
        elif self.turn == BLACK:
            self.update_status("Your turn", "Place a black stone on an empty point.")
        else:
            self.update_status("Agent turn", "White will move automatically.")

        self.draw_board()

    def update_status(self, title, message):
        self.status_label.config(text=title)
        self.message_label.config(text=message)

    def log(self, message):
        self.log_box.insert(0, message)
        if self.log_box.size() > 12:
            self.log_box.delete(12, tk.END)

    def point_name(self, row, col):
        letters = "ABCDEFGHJKLMNOPQRST"
        label = letters[col] if col < len(letters) else str(col + 1)
        return f"{label}{row + 1}"

    def board_metrics(self):
        width = max(320, self.canvas.winfo_width())
        height = max(320, self.canvas.winfo_height())
        board_pixels = min(width, height) - 36
        margin = 24
        cell = board_pixels / (self.board_size - 1)
        left = (width - board_pixels) / 2
        top = (height - board_pixels) / 2
        stone_radius = max(5, cell * 0.42)
        return left, top, cell, stone_radius

    def event_to_point(self, event):
        left, top, cell, _stone_radius = self.board_metrics()
        col = round((event.x - left) / cell)
        row = round((event.y - top) / cell)

        if not self.on_board(row, col):
            return None

        x = left + col * cell
        y = top + row * cell
        if ((event.x - x) ** 2 + (event.y - y) ** 2) ** 0.5 > cell * 0.43:
            return None

        return row, col

    def on_motion(self, event):
        self.hover = self.event_to_point(event)
        self.draw_board()

    def on_leave(self, _event):
        self.hover = None
        self.draw_board()

    def draw_board(self):
        self.canvas.delete("all")
        left, top, cell, stone_radius = self.board_metrics()
        board_span = cell * (self.board_size - 1)

        self.canvas.create_rectangle(
            left - 24,
            top - 24,
            left + board_span + 24,
            top + board_span + 24,
            fill="#d9a957",
            outline="#b17b31",
            width=2,
        )

        for index in range(self.board_size):
            pos = top + index * cell
            self.canvas.create_line(left, pos, left + board_span, pos, fill="#4d3118", width=1)
            pos = left + index * cell
            self.canvas.create_line(pos, top, pos, top + board_span, fill="#4d3118", width=1)

        for row, col in self.star_points():
            x = left + col * cell
            y = top + row * cell
            radius = max(2, cell * 0.055)
            self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill="#4d3118", outline="")

        for row in range(self.board_size):
            for col in range(self.board_size):
                color = self.board[row][col]
                if color != EMPTY:
                    self.draw_stone(row, col, color, left, top, cell, stone_radius)

        if self.hover and self.turn == BLACK and not self.game_over:
            row, col = self.hover
            if self.move_result(self.board, row, col, BLACK):
                x = left + col * cell
                y = top + row * cell
                r = stone_radius
                self.canvas.create_oval(x - r, y - r, x + r, y + r, fill="#1a2028", outline="", stipple="gray50")

    def draw_stone(self, row, col, color, left, top, cell, radius):
        x = left + col * cell
        y = top + row * cell
        fill = "#111820" if color == BLACK else "#f6f1e6"
        outline = "#050607" if color == BLACK else "#bdb5a5"
        shine = "#4a5562" if color == BLACK else "#ffffff"

        self.canvas.create_oval(
            x - radius + 2,
            y - radius + 3,
            x + radius + 2,
            y + radius + 3,
            fill="#8c642d",
            outline="",
        )
        self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill=fill, outline=outline, width=2)
        self.canvas.create_oval(
            x - radius * 0.45,
            y - radius * 0.55,
            x - radius * 0.05,
            y - radius * 0.15,
            fill=shine,
            outline="",
        )

    def star_points(self):
        if self.board_size < 7:
            center = self.board_size // 2
            return [(center, center)]
        if self.board_size == 7:
            points = [1, 3, 5]
        elif self.board_size == 9:
            points = [2, 4, 6]
        elif self.board_size == 13:
            points = [3, 6, 9]
        else:
            points = [3, 9, 15]

        return [(row, col) for row in points for col in points]


def main():
    root = tk.Tk()
    GoGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()

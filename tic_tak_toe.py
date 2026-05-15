import tkinter as tk
from tkinter import messagebox
import random
import math

# ─────────────────────────────────────────
#  CONSTANTS
# ─────────────────────────────────────────
HUMAN = "X"
AI    = "O"
EMPTY = ""

WINNING_COMBOS = [
    [0,1,2], [3,4,5], [6,7,8],  # rows
    [0,3,6], [1,4,7], [2,5,8],  # cols
    [0,4,8], [2,4,6]             # diagonals
]

# ─────────────────────────────────────────
#  GAME LOGIC
# ─────────────────────────────────────────
def check_winner(board, player):
    return any(all(board[i] == player for i in combo) for combo in WINNING_COMBOS)

def get_winning_combo(board, player):
    for combo in WINNING_COMBOS:
        if all(board[i] == player for i in combo):
            return combo
    return None

def is_draw(board):
    return all(cell != EMPTY for cell in board) and \
           not check_winner(board, HUMAN) and \
           not check_winner(board, AI)

def get_empty(board):
    return [i for i, cell in enumerate(board) if cell == EMPTY]

# ── Minimax (Hard mode) ──────────────────
def minimax(board, depth, is_maximizing, alpha, beta):
    if check_winner(board, AI):
        return 10 - depth
    if check_winner(board, HUMAN):
        return depth - 10
    if not get_empty(board):
        return 0

    if is_maximizing:
        best = -math.inf
        for i in get_empty(board):
            board[i] = AI
            score = minimax(board, depth+1, False, alpha, beta)
            board[i] = EMPTY
            best = max(best, score)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best
    else:
        best = math.inf
        for i in get_empty(board):
            board[i] = HUMAN
            score = minimax(board, depth+1, True, alpha, beta)
            board[i] = EMPTY
            best = min(best, score)
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best

def best_move_hard(board):
    best_score = -math.inf
    move = None
    for i in get_empty(board):
        board[i] = AI
        score = minimax(board, 0, False, -math.inf, math.inf)
        board[i] = EMPTY
        if score > best_score:
            best_score = score
            move = i
    return move

# ── Easy mode (random with occasional smart) ──
def best_move_easy(board):
    # Win if possible
    for i in get_empty(board):
        board[i] = AI
        if check_winner(board, AI):
            board[i] = EMPTY
            return i
        board[i] = EMPTY
    # Block human win 40% of the time
    if random.random() < 0.4:
        for i in get_empty(board):
            board[i] = HUMAN
            if check_winner(board, HUMAN):
                board[i] = EMPTY
                return i
            board[i] = EMPTY
    # Otherwise random
    return random.choice(get_empty(board))


# ─────────────────────────────────────────
#  GUI
# ─────────────────────────────────────────
class TicTacToe:
    def __init__(self, root):
        self.root = root
        self.root.title("Tic-Tac-Toe AI")
        self.root.geometry("480x620")
        self.root.resizable(False, False)
        self.root.configure(bg="#0f172a")

        self.board      = [EMPTY] * 9
        self.buttons    = []
        self.game_over  = False
        self.mode       = tk.StringVar(value="Hard")
        self.scores     = {"You": 0, "AI": 0, "Draw": 0}

        self._build_ui()
        self._update_status("Your turn! You are ✕")

    # ── Build UI ────────────────────────
    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg="#1e3a8a", pady=12)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="🎮 Tic-Tac-Toe AI",
                 font=("Helvetica", 18, "bold"),
                 bg="#1e3a8a", fg="#ffffff").pack()

        # Mode selector
        mode_frame = tk.Frame(self.root, bg="#0f172a", pady=8)
        mode_frame.pack(fill=tk.X)

        tk.Label(mode_frame, text="Difficulty:",
                 font=("Helvetica", 11), bg="#0f172a", fg="#94a3b8").pack(side=tk.LEFT, padx=16)

        for m in ["Easy", "Hard"]:
            rb = tk.Radiobutton(
                mode_frame, text=m, variable=self.mode, value=m,
                font=("Helvetica", 11, "bold"),
                bg="#0f172a", fg="#60a5fa",
                activebackground="#0f172a", activeforeground="#ffffff",
                selectcolor="#1e3a8a",
                command=self._new_game
            )
            rb.pack(side=tk.LEFT, padx=8)

        # Scoreboard
        score_frame = tk.Frame(self.root, bg="#1e293b", pady=8)
        score_frame.pack(fill=tk.X, padx=16, pady=(4,0))

        self.score_labels = {}
        for col, (key, color) in enumerate([("You","#4ade80"), ("Draw","#facc15"), ("AI","#f87171")]):
            f = tk.Frame(score_frame, bg="#1e293b")
            f.grid(row=0, column=col, padx=20)
            tk.Label(f, text=key, font=("Helvetica", 10),
                     bg="#1e293b", fg="#94a3b8").pack()
            lbl = tk.Label(f, text="0", font=("Helvetica", 22, "bold"),
                           bg="#1e293b", fg=color)
            lbl.pack()
            self.score_labels[key] = lbl
        score_frame.columnconfigure([0,1,2], weight=1)

        # Status bar
        self.status_var = tk.StringVar()
        self.status_lbl = tk.Label(
            self.root, textvariable=self.status_var,
            font=("Helvetica", 12, "bold"),
            bg="#0f172a", fg="#e2e8f0", pady=8
        )
        self.status_lbl.pack()

        # Board
        board_frame = tk.Frame(self.root, bg="#1e3a8a", padx=4, pady=4)
        board_frame.pack(pady=4)

        for i in range(9):
            btn = tk.Button(
                board_frame, text="",
                font=("Helvetica", 36, "bold"),
                width=3, height=1,
                bg="#1e293b", fg="#ffffff",
                activebackground="#334155",
                relief=tk.FLAT, bd=0,
                cursor="hand2",
                command=lambda idx=i: self._human_move(idx)
            )
            btn.grid(row=i//3, column=i%3, padx=3, pady=3)
            self.buttons.append(btn)

        # Buttons row
        btn_row = tk.Frame(self.root, bg="#0f172a", pady=10)
        btn_row.pack()

        tk.Button(btn_row, text="🔄  New Game",
                  font=("Helvetica", 11, "bold"),
                  bg="#2563eb", fg="#ffffff",
                  activebackground="#1d4ed8",
                  relief=tk.FLAT, padx=20, pady=8,
                  cursor="hand2",
                  command=self._new_game).pack(side=tk.LEFT, padx=8)

        tk.Button(btn_row, text="🗑  Reset Score",
                  font=("Helvetica", 11, "bold"),
                  bg="#475569", fg="#ffffff",
                  activebackground="#334155",
                  relief=tk.FLAT, padx=20, pady=8,
                  cursor="hand2",
                  command=self._reset_scores).pack(side=tk.LEFT, padx=8)

    # ── Game Actions ─────────────────────
    def _human_move(self, idx):
        if self.game_over or self.board[idx] != EMPTY:
            return
        self._place(idx, HUMAN)
        if self._check_end():
            return
        self._update_status("🤖 AI is thinking...")
        self.root.after(400, self._ai_move)

    def _ai_move(self):
        empty = get_empty(self.board)
        if not empty:
            return
        if self.mode.get() == "Hard":
            idx = best_move_hard(self.board)
        else:
            idx = best_move_easy(self.board)
        self._place(idx, AI)
        self._check_end()

    def _place(self, idx, player):
        self.board[idx] = player
        symbol = "✕" if player == HUMAN else "◯"
        color  = "#4ade80" if player == HUMAN else "#f87171"
        self.buttons[idx].config(text=symbol, fg=color,
                                  activeforeground=color,
                                  state=tk.DISABLED)

    def _check_end(self):
        if check_winner(self.board, HUMAN):
            combo = get_winning_combo(self.board, HUMAN)
            self._highlight(combo, "#4ade80")
            self._update_status("🎉 You Win!", "#4ade80")
            self._end_game("You")
            return True
        if check_winner(self.board, AI):
            combo = get_winning_combo(self.board, AI)
            self._highlight(combo, "#f87171")
            self._update_status("🤖 AI Wins!", "#f87171")
            self._end_game("AI")
            return True
        if is_draw(self.board):
            self._update_status("🤝 It's a Draw!", "#facc15")
            self._end_game("Draw")
            return True
        # Game continues
        if any(cell == HUMAN for cell in self.board):
            self._update_status("Your turn! You are ✕")
        return False

    def _highlight(self, combo, color):
        for i in combo:
            self.buttons[i].config(bg=color, fg="#0f172a")

    def _end_game(self, result):
        self.game_over = True
        self.scores[result] += 1
        self.score_labels[result].config(text=str(self.scores[result]))
        for btn in self.buttons:
            btn.config(state=tk.DISABLED)

    def _update_status(self, msg, color="#e2e8f0"):
        self.status_var.set(msg)
        self.status_lbl.config(fg=color)

    def _new_game(self):
        self.board     = [EMPTY] * 9
        self.game_over = False
        for btn in self.buttons:
            btn.config(text="", state=tk.NORMAL,
                       bg="#1e293b", fg="#ffffff")
        self._update_status("Your turn! You are ✕")

    def _reset_scores(self):
        self.scores = {"You": 0, "AI": 0, "Draw": 0}
        for key, lbl in self.score_labels.items():
            lbl.config(text="0")
        self._new_game()


# ─────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app  = TicTacToe(root)
    root.mainloop()
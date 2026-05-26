import tkinter as tk
from tkinter import ttk, scrolledtext
import math
import random

# ─────────────────────────────────────────
#  DATASET  (built-in, no CSV needed)
# ─────────────────────────────────────────
MOVIES = [
    {"id":1,  "title":"The Dark Knight",        "genres":["Action","Crime","Drama"],         "year":2008, "rating":9.0},
    {"id":2,  "title":"Inception",              "genres":["Action","Sci-Fi","Thriller"],      "year":2010, "rating":8.8},
    {"id":3,  "title":"Interstellar",           "genres":["Sci-Fi","Drama","Adventure"],      "year":2014, "rating":8.6},
    {"id":4,  "title":"The Matrix",             "genres":["Action","Sci-Fi"],                 "year":1999, "rating":8.7},
    {"id":5,  "title":"Avengers: Endgame",      "genres":["Action","Adventure","Sci-Fi"],     "year":2019, "rating":8.4},
    {"id":6,  "title":"The Godfather",          "genres":["Crime","Drama"],                   "year":1972, "rating":9.2},
    {"id":7,  "title":"Pulp Fiction",           "genres":["Crime","Drama","Thriller"],        "year":1994, "rating":8.9},
    {"id":8,  "title":"The Shawshank Redemption","genres":["Drama"],                          "year":1994, "rating":9.3},
    {"id":9,  "title":"Forrest Gump",           "genres":["Drama","Romance"],                 "year":1994, "rating":8.8},
    {"id":10, "title":"The Lion King",          "genres":["Animation","Adventure","Drama"],   "year":1994, "rating":8.5},
    {"id":11, "title":"Titanic",                "genres":["Drama","Romance"],                 "year":1997, "rating":7.9},
    {"id":12, "title":"Gladiator",              "genres":["Action","Adventure","Drama"],      "year":2000, "rating":8.5},
    {"id":13, "title":"The Silence of the Lambs","genres":["Crime","Drama","Thriller"],       "year":1991, "rating":8.6},
    {"id":14, "title":"Schindler's List",       "genres":["Biography","Drama","History"],     "year":1993, "rating":9.0},
    {"id":15, "title":"The Avengers",           "genres":["Action","Adventure","Sci-Fi"],     "year":2012, "rating":8.0},
    {"id":16, "title":"Iron Man",               "genres":["Action","Adventure","Sci-Fi"],     "year":2008, "rating":7.9},
    {"id":17, "title":"Doctor Strange",         "genres":["Action","Adventure","Sci-Fi"],     "year":2016, "rating":7.5},
    {"id":18, "title":"Joker",                  "genres":["Crime","Drama","Thriller"],        "year":2019, "rating":8.4},
    {"id":19, "title":"Parasite",               "genres":["Drama","Thriller"],                "year":2019, "rating":8.6},
    {"id":20, "title":"Get Out",                "genres":["Horror","Mystery","Thriller"],     "year":2017, "rating":7.7},
    {"id":21, "title":"A Beautiful Mind",       "genres":["Biography","Drama"],               "year":2001, "rating":8.2},
    {"id":22, "title":"Good Will Hunting",      "genres":["Drama","Romance"],                 "year":1997, "rating":8.3},
    {"id":23, "title":"The Prestige",           "genres":["Drama","Mystery","Sci-Fi"],        "year":2006, "rating":8.5},
    {"id":24, "title":"Memento",                "genres":["Mystery","Thriller"],              "year":2000, "rating":8.4},
    {"id":25, "title":"Whiplash",               "genres":["Drama","Music"],                   "year":2014, "rating":8.5},
    {"id":26, "title":"La La Land",             "genres":["Drama","Music","Romance"],         "year":2016, "rating":8.0},
    {"id":27, "title":"The Grand Budapest Hotel","genres":["Adventure","Comedy","Drama"],     "year":2014, "rating":8.1},
    {"id":28, "title":"Spirited Away",          "genres":["Animation","Adventure","Fantasy"], "year":2001, "rating":8.6},
    {"id":29, "title":"Your Name",              "genres":["Animation","Drama","Fantasy"],     "year":2016, "rating":8.4},
    {"id":30, "title":"Coco",                   "genres":["Animation","Adventure","Drama"],   "year":2017, "rating":8.4},
]

# Simulated user ratings  {user_id: {movie_id: rating}}
USER_RATINGS = {
    "Alice":   {1:9, 2:8, 4:9, 6:7, 7:8, 13:9, 18:8, 24:9},
    "Bob":     {3:9, 2:8, 5:7, 15:8, 16:9, 17:7, 4:8},
    "Carol":   {8:10, 9:9, 11:8, 14:10, 21:9, 22:8, 25:9},
    "Dave":    {6:10, 7:9, 13:8, 18:9, 19:9, 20:7, 24:8},
    "Eve":     {10:9, 28:10, 29:9, 30:9, 27:8, 26:8},
    "Frank":   {1:8, 4:9, 5:8, 12:9, 15:8, 16:7, 2:7},
    "Grace":   {8:9, 9:8, 11:9, 22:9, 26:8, 25:7, 14:8},
    "Hank":    {2:9, 3:10, 23:9, 24:8, 19:8, 7:7, 13:8},
}

ALL_GENRES = sorted({g for m in MOVIES for g in m["genres"]})
MOVIE_TITLES = [m["title"] for m in MOVIES]

# ─────────────────────────────────────────
#  CONTENT-BASED FILTERING
# ─────────────────────────────────────────
def genre_vector(movie):
    return [1 if g in movie["genres"] else 0 for g in ALL_GENRES]

def cosine_similarity(v1, v2):
    dot   = sum(a*b for a,b in zip(v1,v2))
    norm1 = math.sqrt(sum(a*a for a in v1))
    norm2 = math.sqrt(sum(b*b for b in v2))
    return dot / (norm1 * norm2) if norm1 and norm2 else 0

def content_based(movie_title, top_n=5):
    source = next((m for m in MOVIES if m["title"] == movie_title), None)
    if not source:
        return []
    src_vec = genre_vector(source)
    scores = []
    for m in MOVIES:
        if m["title"] == movie_title:
            continue
        sim = cosine_similarity(src_vec, genre_vector(m))
        # boost by rating proximity
        rating_sim = 1 - abs(m["rating"] - source["rating"]) / 10
        combined = 0.7 * sim + 0.3 * rating_sim
        scores.append((m, combined))
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_n]

# ─────────────────────────────────────────
#  COLLABORATIVE FILTERING
# ─────────────────────────────────────────
def user_similarity(u1_ratings, u2_ratings):
    common = set(u1_ratings) & set(u2_ratings)
    if len(common) < 2:
        return 0
    v1 = [u1_ratings[m] for m in common]
    v2 = [u2_ratings[m] for m in common]
    mean1 = sum(v1)/len(v1)
    mean2 = sum(v2)/len(v2)
    num   = sum((a-mean1)*(b-mean2) for a,b in zip(v1,v2))
    den   = math.sqrt(sum((a-mean1)**2 for a in v1)) * math.sqrt(sum((b-mean2)**2 for b in v2))
    return num/den if den else 0

def collaborative(user_ratings_input, top_n=5):
    # Find similar users
    similarities = []
    for uname, uratings in USER_RATINGS.items():
        sim = user_similarity(user_ratings_input, uratings)
        if sim > 0:
            similarities.append((uname, sim, uratings))
    if not similarities:
        # fallback: top rated unseen movies
        seen = set(user_ratings_input.keys())
        unseen = [m for m in MOVIES if m["id"] not in seen]
        unseen.sort(key=lambda x: x["rating"], reverse=True)
        return [(m, m["rating"]/10) for m in unseen[:top_n]]

    similarities.sort(key=lambda x: x[1], reverse=True)
    seen_by_user = set(user_ratings_input.keys())
    movie_scores = {}

    for _, sim, uratings in similarities[:3]:
        for mid, rating in uratings.items():
            if mid not in seen_by_user:
                if mid not in movie_scores:
                    movie_scores[mid] = [0, 0]
                movie_scores[mid][0] += sim * rating
                movie_scores[mid][1] += abs(sim)

    results = []
    for mid, (num, den) in movie_scores.items():
        pred = num/den if den else 0
        movie = next((m for m in MOVIES if m["id"] == mid), None)
        if movie:
            results.append((movie, pred/10))
    results.sort(key=lambda x: x[1], reverse=True)
    return results[:top_n]

# ─────────────────────────────────────────
#  HYBRID
# ─────────────────────────────────────────
def hybrid(movie_title, user_ratings_input, top_n=5):
    cb = {m["title"]: s for m, s in content_based(movie_title, top_n=15)}
    cf = {m["title"]: s for m, s in collaborative(user_ratings_input, top_n=15)}
    all_titles = set(cb) | set(cf)
    combined = []
    for t in all_titles:
        s = 0.5 * cb.get(t, 0) + 0.5 * cf.get(t, 0)
        movie = next((m for m in MOVIES if m["title"] == t), None)
        if movie:
            combined.append((movie, s))
    combined.sort(key=lambda x: x[1], reverse=True)
    return combined[:top_n]


# ─────────────────────────────────────────
#  GUI
# ─────────────────────────────────────────
class MovieRecommender:
    def __init__(self, root):
        self.root = root
        self.root.title("🎬 CineMatch — Movie Recommender")
        self.root.geometry("780x680")
        self.root.resizable(False, False)
        self.root.configure(bg="#0f172a")

        self.user_ratings = {}
        self.selected_movie = tk.StringVar()
        self.filter_mode = tk.StringVar(value="Hybrid")
        self.rating_var  = tk.StringVar(value="8")

        self._build_ui()

    # ── UI ───────────────────────────────
    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg="#7c3aed", pady=12)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="🎬 CineMatch",
                 font=("Helvetica", 20, "bold"),
                 bg="#7c3aed", fg="#ffffff").pack(side=tk.LEFT, padx=20)
        tk.Label(hdr, text="AI Movie Recommendation System",
                 font=("Helvetica", 11),
                 bg="#7c3aed", fg="#ddd6fe").pack(side=tk.LEFT)

        # ── Left Panel ──
        main = tk.Frame(self.root, bg="#0f172a")
        main.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        left = tk.Frame(main, bg="#1e293b", padx=12, pady=12, width=280)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0,8))
        left.pack_propagate(False)

        # Movie selector
        tk.Label(left, text="🎥 Select a Movie You Like",
                 font=("Helvetica", 11, "bold"),
                 bg="#1e293b", fg="#a78bfa").pack(anchor=tk.W, pady=(0,4))

        self.movie_combo = ttk.Combobox(
            left, textvariable=self.selected_movie,
            values=MOVIE_TITLES, state="readonly",
            font=("Helvetica", 10), width=28
        )
        self.movie_combo.pack(fill=tk.X, pady=(0,10))
        self.movie_combo.set("Inception")
        self.movie_combo.bind("<<ComboboxSelected>>", self._on_movie_select)

        # Movie info card
        self.info_frame = tk.Frame(left, bg="#0f172a", padx=8, pady=8)
        self.info_frame.pack(fill=tk.X, pady=(0,10))
        self.info_label = tk.Label(self.info_frame, text="",
                                   font=("Helvetica", 10),
                                   bg="#0f172a", fg="#94a3b8",
                                   justify=tk.LEFT, wraplength=220)
        self.info_label.pack(anchor=tk.W)
        self._on_movie_select()

        # Rating input
        tk.Label(left, text="⭐ Your Rating for This Movie",
                 font=("Helvetica", 11, "bold"),
                 bg="#1e293b", fg="#a78bfa").pack(anchor=tk.W, pady=(4,4))

        rate_row = tk.Frame(left, bg="#1e293b")
        rate_row.pack(fill=tk.X, pady=(0,6))
        self.rating_scale = tk.Scale(
            rate_row, from_=1, to=10, orient=tk.HORIZONTAL,
            variable=self.rating_var,
            bg="#1e293b", fg="#f1f5f9", highlightthickness=0,
            troughcolor="#334155", activebackground="#7c3aed",
            font=("Helvetica", 9), length=180
        )
        self.rating_scale.pack(side=tk.LEFT)
        tk.Label(rate_row, textvariable=self.rating_var,
                 font=("Helvetica", 14, "bold"),
                 bg="#1e293b", fg="#facc15", width=3).pack(side=tk.LEFT)

        tk.Button(left, text="➕  Add Rating",
                  font=("Helvetica", 10, "bold"),
                  bg="#7c3aed", fg="#ffffff",
                  activebackground="#6d28d9",
                  relief=tk.FLAT, pady=6, cursor="hand2",
                  command=self._add_rating).pack(fill=tk.X, pady=(0,8))

        # Rated movies list
        tk.Label(left, text="📋 Your Ratings",
                 font=("Helvetica", 11, "bold"),
                 bg="#1e293b", fg="#a78bfa").pack(anchor=tk.W, pady=(4,4))

        self.rated_box = tk.Listbox(
            left, font=("Helvetica", 9),
            bg="#0f172a", fg="#94a3b8",
            selectbackground="#7c3aed",
            relief=tk.FLAT, height=7
        )
        self.rated_box.pack(fill=tk.X)

        tk.Button(left, text="🗑  Clear Ratings",
                  font=("Helvetica", 9),
                  bg="#334155", fg="#94a3b8",
                  activebackground="#475569",
                  relief=tk.FLAT, pady=4, cursor="hand2",
                  command=self._clear_ratings).pack(fill=tk.X, pady=(4,0))

        # ── Right Panel ──
        right = tk.Frame(main, bg="#1e293b", padx=12, pady=12)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Filter mode
        top_row = tk.Frame(right, bg="#1e293b")
        top_row.pack(fill=tk.X, pady=(0,8))

        tk.Label(top_row, text="Method:",
                 font=("Helvetica", 10),
                 bg="#1e293b", fg="#94a3b8").pack(side=tk.LEFT)

        for mode in ["Content-Based", "Collaborative", "Hybrid"]:
            tk.Radiobutton(
                top_row, text=mode,
                variable=self.filter_mode, value=mode,
                font=("Helvetica", 10, "bold"),
                bg="#1e293b", fg="#a78bfa",
                activebackground="#1e293b",
                selectcolor="#0f172a"
            ).pack(side=tk.LEFT, padx=6)

        # Recommend button
        tk.Button(right, text="🎬  Get Recommendations",
                  font=("Helvetica", 12, "bold"),
                  bg="#7c3aed", fg="#ffffff",
                  activebackground="#6d28d9",
                  relief=tk.FLAT, pady=10, cursor="hand2",
                  command=self._recommend).pack(fill=tk.X, pady=(0,10))

        # Results area
        tk.Label(right, text="🍿 Recommended For You",
                 font=("Helvetica", 12, "bold"),
                 bg="#1e293b", fg="#e2e8f0").pack(anchor=tk.W, pady=(0,6))

        self.result_display = scrolledtext.ScrolledText(
            right, wrap=tk.WORD, state=tk.DISABLED,
            font=("Helvetica", 11),
            bg="#0f172a", fg="#e2e8f0",
            relief=tk.FLAT, padx=10, pady=10,
            spacing3=4
        )
        self.result_display.pack(fill=tk.BOTH, expand=True)

        self.result_display.tag_config("title",   foreground="#a78bfa", font=("Helvetica", 12, "bold"))
        self.result_display.tag_config("info",    foreground="#94a3b8", font=("Helvetica", 10))
        self.result_display.tag_config("score",   foreground="#facc15", font=("Helvetica", 10, "bold"))
        self.result_display.tag_config("genre",   foreground="#34d399", font=("Helvetica", 10))
        self.result_display.tag_config("divider", foreground="#1e293b", font=("Helvetica", 8))
        self.result_display.tag_config("header",  foreground="#7c3aed", font=("Helvetica", 11, "bold"))
        self.result_display.tag_config("bar",     foreground="#7c3aed", font=("Helvetica", 11))

        # Show initial recommendations
        self._recommend()

    def _on_movie_select(self, event=None):
        title = self.selected_movie.get()
        movie = next((m for m in MOVIES if m["title"] == title), None)
        if movie:
            info = (f"📅 Year : {movie['year']}\n"
                    f"⭐ IMDb : {movie['rating']}/10\n"
                    f"🎭 Genre: {', '.join(movie['genres'])}")
            self.info_label.config(text=info)

    def _add_rating(self):
        title  = self.selected_movie.get()
        rating = int(self.rating_var.get())
        movie  = next((m for m in MOVIES if m["title"] == title), None)
        if movie:
            self.user_ratings[movie["id"]] = rating
            self._refresh_rated_box()

    def _refresh_rated_box(self):
        self.rated_box.delete(0, tk.END)
        for mid, r in self.user_ratings.items():
            movie = next((m for m in MOVIES if m["id"] == mid), None)
            if movie:
                short = movie["title"][:22] + "…" if len(movie["title"]) > 22 else movie["title"]
                self.rated_box.insert(tk.END, f"⭐{r}  {short}")

    def _clear_ratings(self):
        self.user_ratings = {}
        self.rated_box.delete(0, tk.END)

    def _recommend(self):
        mode  = self.filter_mode.get()
        title = self.selected_movie.get()
        movie = next((m for m in MOVIES if m["title"] == title), None)
        if not movie:
            return

        if not self.user_ratings:
            # seed with selected movie rating
            self.user_ratings[movie["id"]] = 8

        if mode == "Content-Based":
            results = content_based(title, top_n=5)
            label   = "🔍 Content-Based Filtering"
            desc    = "Based on similar genres & ratings"
        elif mode == "Collaborative":
            results = collaborative(self.user_ratings, top_n=5)
            label   = "👥 Collaborative Filtering"
            desc    = "Based on users with similar taste"
        else:
            results = hybrid(title, self.user_ratings, top_n=5)
            label   = "🔀 Hybrid Filtering"
            desc    = "Content-Based + Collaborative combined"

        self._display_results(results, label, desc, title)

    def _display_results(self, results, label, desc, source_title):
        self.result_display.config(state=tk.NORMAL)
        self.result_display.delete(1.0, tk.END)

        self.result_display.insert(tk.END, f"{label}\n", "header")
        self.result_display.insert(tk.END, f"{desc}  •  Because you liked: {source_title}\n\n", "info")

        if not results:
            self.result_display.insert(tk.END, "No recommendations found. Try rating more movies!", "info")
        else:
            for rank, (movie, score) in enumerate(results, 1):
                pct    = min(int(score * 100), 100)
                filled = int(pct / 10)
                bar    = "█" * filled + "░" * (10 - filled)

                self.result_display.insert(tk.END, f"{rank}.  {movie['title']}\n", "title")
                self.result_display.insert(tk.END,
                    f"    📅 {movie['year']}   ⭐ IMDb {movie['rating']}/10\n", "info")
                self.result_display.insert(tk.END,
                    f"    🎭 {' · '.join(movie['genres'])}\n", "genre")
                self.result_display.insert(tk.END, f"    Match: ", "info")
                self.result_display.insert(tk.END, f"{bar} {pct}%\n", "bar")
                self.result_display.insert(tk.END, "    " + "─"*44 + "\n", "divider")

        self.result_display.config(state=tk.DISABLED)
        self.result_display.yview(tk.END)


# ─────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TCombobox",
                    fieldbackground="#334155",
                    background="#334155",
                    foreground="#f1f5f9",
                    selectbackground="#7c3aed",
                    selectforeground="#ffffff")
    app = MovieRecommender(root)
    root.mainloop()
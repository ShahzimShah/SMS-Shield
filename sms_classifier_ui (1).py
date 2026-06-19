"""
SMS Shield — Privacy-Preserving Classifier
Light theme, refreshing palette, professional layout.
Standard library only: tkinter, json, re, math, collections
Place nb_model.json + tox_model.json in the same folder, then run.
"""

import tkinter as tk
from tkinter import font as tkfont
import json, re, math
from collections import Counter

# ─── NLP helpers ──────────────────────────────────────────────────────────────

def clean_text(text):
    text = text.lower()
    text = re.sub(r"[^a-z\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def tokenize(text):
    return [w for w in text.split() if len(w) > 1]

def classify_spam(tokens, m):
    ls = math.log(m["p_spam"]); lh = math.log(m["p_ham"])
    vs = m["vocab_size"]; stw = m["spam_total_words"]; htw = m["ham_total_words"]
    for w in tokens:
        ls += math.log((m["spam_counts"].get(w, 0) + 1) / (stw + vs))
        lh += math.log((m["ham_counts"].get(w,  0) + 1) / (htw + vs))
    conf = 1 / (1 + math.exp(-(ls - lh)))
    return ("Spam", conf) if ls > lh else ("Ham", 1 - conf)

def classify_toxicity(tokens, m):
    tc = m["tox_counts"]; vs = m["tox_vocab_size"]; tw = m["tox_total_words"]
    scores = {}
    for lbl in tc:
        s = math.log(m["tox_priors"][lbl])
        for w in tokens:
            s += math.log((tc[lbl].get(w, 0) + 1) / (tw[lbl] + vs))
        scores[lbl] = s
    best = max(scores, key=scores.get)
    diff = scores.get("Toxic", 0) - scores.get("Not Toxic", 0)
    conf = 1 / (1 + math.exp(-diff))
    return ("Toxic", conf) if best == "Toxic" else ("Not Toxic", 1 - conf)

def load_spam_model(path):
    with open(path) as f: m = json.load(f)
    m["spam_counts"] = Counter(m["spam_counts"])
    m["ham_counts"]  = Counter(m["ham_counts"])
    return m

def load_tox_model(path):
    with open(path) as f: m = json.load(f)
    m["tox_counts"] = {l: Counter(c) for l, c in m["tox_counts"].items()}
    return m

# ─── Palette ──────────────────────────────────────────────────────────────────

PAGE     = "#EEF2F9"
SURFACE  = "#FFFFFF"
SURFACE2 = "#F5F7FC"
BORDER   = "#D8DEF0"
ACCENT   = "#4A6CF7"
ACCENT_L = "#EEF1FE"

TXT1  = "#1A1F36"
TXT2  = "#6B7594"
TXT3  = "#A0AABF"

GRN   = "#16A370"
GRN_L = "#E4F6EF"
RED   = "#E0394A"
RED_L = "#FDECEE"
AMB   = "#D97706"

# ─── App ──────────────────────────────────────────────────────────────────────

class App(tk.Tk):
    DEBOUNCE = 380

    def __init__(self):
        super().__init__()
        self.title("SMS Shield")
        self.geometry("800x700")
        self.minsize(660, 600)
        self.configure(bg=PAGE)
        self.resizable(True, True)
        self._after_id           = None
        self._placeholder_active = True
        self.spam_model          = None
        self.tox_model           = None
        self._define_fonts()
        self._build_ui()
        self._load_models()

    # ── fonts ──────────────────────────────────────────────────────────────────
    def _define_fonts(self):
        def F(size, bold=False):
            return tkfont.Font(family="Segoe UI", size=size,
                               weight="bold" if bold else "normal")
        self.fAppName = F(17, True)
        self.fTagline = F(9)
        self.fLabel   = F(9,  True)
        self.fInput   = F(12)
        self.fVerdict = F(21, True)
        self.fPill    = F(9,  True)
        self.fPct     = F(11, True)
        self.fSmall   = F(9)
        self.fMed     = F(10)

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build_ui(self):

        # ── top bar ──────────────────────────────────────────────────────────
        topbar = tk.Frame(self, bg=SURFACE, height=60)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        left = tk.Frame(topbar, bg=SURFACE)
        left.pack(side="left", padx=26, fill="y")

        dot_c = tk.Canvas(left, width=12, height=12, bg=SURFACE, highlightthickness=0)
        dot_c.pack(side="left", padx=(0,8), pady=24)
        dot_c.create_oval(1, 1, 11, 11, fill=ACCENT, outline="")

        tk.Label(left, text="SMS Shield", font=self.fAppName,
                 fg=TXT1, bg=SURFACE).pack(side="left")
        tk.Label(left, text="  ·  Privacy-preserving, on-device analysis",
                 font=self.fTagline, fg=TXT2, bg=SURFACE).pack(side="left", pady=(6,0))

        badge = tk.Frame(topbar, bg=ACCENT_L, padx=12, pady=6)
        badge.pack(side="right", padx=24, pady=14)
        tk.Label(badge, text="🔒  LOCAL ONLY", font=self.fSmall,
                 fg=ACCENT, bg=ACCENT_L).pack()

        # accent line
        tk.Frame(self, bg=ACCENT, height=3).pack(fill="x")

        # ── scrollable body ───────────────────────────────────────────────────
        body = tk.Frame(self, bg=PAGE)
        body.pack(fill="both", expand=True, padx=28, pady=22)

        # ── INPUT CARD ────────────────────────────────────────────────────────
        in_outer = tk.Frame(body, bg=BORDER)
        in_outer.pack(fill="x", pady=(0, 18))

        in_card = tk.Frame(in_outer, bg=SURFACE, padx=22, pady=20)
        in_card.pack(fill="x", padx=1, pady=1)

        tk.Label(in_card, text="YOUR MESSAGE", font=self.fLabel,
                 fg=TXT2, bg=SURFACE).pack(anchor="w", pady=(0, 8))

        # text widget — sit in a 1px border frame
        txt_border = tk.Frame(in_card, bg=BORDER)
        txt_border.pack(fill="x")

        txt_inner = tk.Frame(txt_border, bg=SURFACE2)
        txt_inner.pack(fill="x", padx=1, pady=1)

        self.txt = tk.Text(
            txt_inner,
            height=5,
            font=self.fInput,
            bg=SURFACE2,
            fg=TXT3,
            insertbackground=ACCENT,
            relief="flat",
            bd=10,
            wrap="word",
            undo=True,
            selectbackground=ACCENT_L,
            selectforeground=TXT1,
        )
        self.txt.pack(fill="x")
        self.txt.insert("1.0", "Type or paste an SMS / WhatsApp message here…")
        self.txt.bind("<KeyRelease>", self._on_key)
        self.txt.bind("<FocusIn>",    self._ph_clear)
        self.txt.bind("<FocusOut>",   self._ph_restore)

        # row: hint + clear
        ctrl = tk.Frame(in_card, bg=SURFACE)
        ctrl.pack(fill="x", pady=(10, 0))

        self.hint_lbl = tk.Label(
            ctrl, text="Start typing — both checks run automatically",
            font=self.fSmall, fg=TXT2, bg=SURFACE, anchor="w")
        self.hint_lbl.pack(side="left")

        clr = tk.Label(ctrl, text="  Clear  ", font=self.fSmall,
                       fg=ACCENT, bg=ACCENT_L, cursor="hand2", padx=4, pady=3)
        clr.pack(side="right")
        clr.bind("<Button-1>", lambda _: self._clear())

        # ── RESULTS LABEL ─────────────────────────────────────────────────────
        tk.Label(body, text="ANALYSIS RESULTS", font=self.fLabel,
                 fg=TXT2, bg=PAGE).pack(anchor="w", pady=(0, 10))

        # ── RESULT CARDS (side by side) ───────────────────────────────────────
        cards_row = tk.Frame(body, bg=PAGE)
        cards_row.pack(fill="both", expand=True)
        cards_row.columnconfigure(0, weight=1)
        cards_row.columnconfigure(1, weight=1)
        cards_row.rowconfigure(0, weight=1)

        self.spam_card = self._result_card(
            cards_row, col=0,
            title="Spam Detection",
            subtitle="Is this message unsolicited spam?",
        )
        self.tox_card = self._result_card(
            cards_row, col=1,
            title="Toxicity Detection",
            subtitle="Does this contain harmful language?",
        )

        # ── STATUS BAR ───────────────────────────────────────────────────────
        sb = tk.Frame(self, bg=SURFACE, height=32)
        sb.pack(fill="x", side="bottom")
        sb.pack_propagate(False)
        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x")

        self.status_lbl = tk.Label(
            sb, text="Loading models…", font=self.fSmall,
            fg=TXT2, bg=SURFACE, anchor="w", padx=18)
        self.status_lbl.pack(side="left", fill="y")

        tk.Label(sb,
                 text="No data ever leaves your device  ·  standard library only",
                 font=self.fSmall, fg=TXT3, bg=SURFACE,
                 anchor="e", padx=18).pack(side="right", fill="y")

    # ── result card factory ───────────────────────────────────────────────────
    def _result_card(self, parent, col, title, subtitle):
        pad = (0, 10) if col == 0 else (10, 0)

        outer = tk.Frame(parent, bg=BORDER)
        outer.grid(row=0, column=col, sticky="nsew", padx=pad)

        inner = tk.Frame(outer, bg=SURFACE, padx=22, pady=22)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        # header
        hdr = tk.Frame(inner, bg=SURFACE)
        hdr.pack(fill="x", pady=(0, 2))

        dot_c = tk.Canvas(hdr, width=10, height=10, bg=SURFACE, highlightthickness=0)
        dot_c.pack(side="left", padx=(0, 7), pady=4)
        dot_id = dot_c.create_oval(1, 1, 9, 9, fill=TXT3, outline="")

        tk.Label(hdr, text=title, font=self.fLabel, fg=TXT2, bg=SURFACE
                 ).pack(side="left")

        # divider
        tk.Frame(inner, bg=BORDER, height=1).pack(fill="x", pady=(8, 14))

        # verdict text
        verdict_lbl = tk.Label(inner, text="—", font=self.fVerdict,
                                fg=TXT3, bg=SURFACE)
        verdict_lbl.pack()

        # pill badge
        pill_outer = tk.Frame(inner, bg=SURFACE)
        pill_outer.pack(pady=(8, 0))
        pill_lbl = tk.Label(pill_outer, text="", font=self.fPill,
                            fg=TXT3, bg=SURFACE2, padx=14, pady=5)
        pill_lbl.pack()

        # confidence section
        tk.Frame(inner, bg=BORDER, height=1).pack(fill="x", pady=(16, 10))

        conf_row = tk.Frame(inner, bg=SURFACE)
        conf_row.pack(fill="x", pady=(0, 6))
        tk.Label(conf_row, text="CONFIDENCE", font=self.fLabel,
                 fg=TXT2, bg=SURFACE).pack(side="left")
        pct_lbl = tk.Label(conf_row, text="", font=self.fPct, fg=TXT3, bg=SURFACE)
        pct_lbl.pack(side="right")

        # bar track
        bar_track = tk.Canvas(inner, height=10, bg=SURFACE2,
                              highlightthickness=1,
                              highlightbackground=BORDER)
        bar_track.pack(fill="x")
        bar_id = bar_track.create_rectangle(0, 0, 0, 10, fill=TXT3, outline="")

        # subtitle
        tk.Label(inner, text=subtitle, font=self.fSmall, fg=TXT3,
                 bg=SURFACE, wraplength=260, justify="left"
                 ).pack(pady=(14, 0), anchor="w")

        return {
            "dot_c": dot_c, "dot_id": dot_id,
            "verdict": verdict_lbl,
            "pill": pill_lbl,
            "pct_lbl": pct_lbl,
            "bar_track": bar_track, "bar_id": bar_id,
        }

    # ── model loading ─────────────────────────────────────────────────────────
    def _load_models(self):
        errs = []
        try:    self.spam_model = load_spam_model("nb_model.json")
        except FileNotFoundError: errs.append("nb_model.json")
        try:    self.tox_model  = load_tox_model("tox_model.json")
        except FileNotFoundError: errs.append("tox_model.json")

        if errs:
            self.status_lbl.config(
                text="⚠  Missing: " + ", ".join(errs) + "  — place them next to this script",
                fg=AMB)
        else:
            self.status_lbl.config(text="✓  Both models loaded and ready", fg=GRN)

    # ── placeholder ───────────────────────────────────────────────────────────
    def _ph_clear(self, _=None):
        if self._placeholder_active:
            self.txt.delete("1.0", "end")
            self.txt.config(fg=TXT1)
            self._placeholder_active = False

    def _ph_restore(self, _=None):
        if not self.txt.get("1.0", "end").strip():
            self.txt.insert("1.0", "Type or paste an SMS / WhatsApp message here…")
            self.txt.config(fg=TXT3)
            self._placeholder_active = True

    # ── input events ──────────────────────────────────────────────────────────
    def _on_key(self, _=None):
        if self._after_id:
            self.after_cancel(self._after_id)
        self._after_id = self.after(self.DEBOUNCE, self._analyse)

    def _clear(self):
        self.txt.delete("1.0", "end")
        self._placeholder_active = False
        self._ph_restore()
        self._reset_cards()
        self.hint_lbl.config(
            text="Start typing — both checks run automatically", fg=TXT2)

    def _reset_cards(self):
        for c in (self.spam_card, self.tox_card):
            c["verdict"].config(text="—", fg=TXT3)
            c["pill"].config(text="", bg=SURFACE2, fg=TXT3)
            c["dot_c"].itemconfig(c["dot_id"], fill=TXT3)
            c["pct_lbl"].config(text="", fg=TXT3)
            self._draw_bar(c, 0, TXT3)

    # ── analysis ─────────────────────────────────────────────────────────────
    def _analyse(self):
        if self._placeholder_active:
            return
        raw = self.txt.get("1.0", "end").strip()
        if not raw:
            self._reset_cards(); return
        if not self.spam_model or not self.tox_model:
            self.hint_lbl.config(
                text="⚠  Model files missing — see status bar", fg=AMB)
            return

        tokens = tokenize(clean_text(raw))
        if not tokens:
            self._reset_cards()
            self.hint_lbl.config(text="Message too short to classify", fg=TXT2)
            return

        sl, sc = classify_spam(tokens, self.spam_model)
        tl, tc = classify_toxicity(tokens, self.tox_model)

        self._update_card(self.spam_card, sl, sc, danger="Spam")
        self._update_card(self.tox_card,  tl, tc, danger="Toxic")

        n = len(tokens)
        self.hint_lbl.config(
            text=f"Analysed {n} token{'s' if n != 1 else ''} · processing done on-device",
            fg=TXT2)

    def _update_card(self, c, label, conf, danger):
        is_bad  = label == danger
        clr     = RED   if is_bad else GRN
        clr_l   = RED_L if is_bad else GRN_L
        icon    = "✗" if is_bad else "✓"
        pill_tx = "High risk" if is_bad else "Looks safe"

        c["verdict"].config(text=f"{icon}  {label}", fg=clr)
        c["pill"].config(text=f"  {pill_tx}  ", fg=clr, bg=clr_l)
        c["dot_c"].itemconfig(c["dot_id"], fill=clr)
        c["pct_lbl"].config(text=f"{conf * 100:.1f}%", fg=clr)
        self._animate_bar(c, conf, clr)

    def _draw_bar(self, c, rel, clr):
        c["bar_track"].update_idletasks()
        w = c["bar_track"].winfo_width()
        c["bar_track"].coords(c["bar_id"], 0, 0, int(w * rel), 10)
        c["bar_track"].itemconfig(c["bar_id"], fill=clr)

    def _animate_bar(self, c, target, clr, steps=24, step=0):
        self._draw_bar(c, (step / steps) * target, clr)
        if step < steps:
            self.after(14, lambda: self._animate_bar(c, target, clr, steps, step + 1))


if __name__ == "__main__":
    App().mainloop()
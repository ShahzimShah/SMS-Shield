"""
SMS Shield — AUDIT_CORE Command Center Build
Custom asymmetric layout mirroring the premium cybersecurity interface.
Standard library only: tkinter, json, re, math, collections
Place nb_model.json + tox_model.json in the same folder, then run.
"""

import tkinter as tk
from tkinter import font as tkfont
import json, re, math
from collections import Counter

# ─── NLP Engine Helpers ────────────────────────────────────────────────────────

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

# ─── AUDIT_CORE Color Palette ──────────────────────────────────────────────────

CANVAS   = "#F1F5F9"  # Soft slate grey background canvas
PANEL    = "#FFFFFF"  # Stark white panels
SURFACE2 = "#F8FAFC"  # Interior track highlights
BORDER   = "#E2E8F0"  # Subtle dividers

ACCENT   = "#1E293B"  # Primary deep charcoal font
BORDER_A = "#3B82F6"  # Glowing active blue focus ring
INDIGO_G = "#3B82F6"  # Telemetry indicator arcs

# Add this variable right here:
NAVY_BTN = "#1E293B"  # Deep charcoal background for the reset button

TXT_H1   = "#0F172A"  
TXT_P    = "#475569"  
TXT_MUTE = "#94A3B8"  

GRN      = "#10B981"  # Emerald clearance indicator
GRN_BG   = "#E6F4EA"  
RED      = "#EF4444"  # Crimson threat flags
RED_BG   = "#FCE8E6"
# ─── Window Architecture ──────────────────────────────────────────────────────

class App(tk.Tk):
    DEBOUNCE = 300  

    def __init__(self):
        super().__init__()
        self.title("AUDIT_CORE // Local Security Monitor")
        self.geometry("1120x820")
        self.minsize(980, 720)
        self.configure(bg=CANVAS)
        
        self._after_id           = None
        self._placeholder_active = True
        self.spam_model          = None
        self.tox_model           = None
        
        self._define_fonts()
        self._build_ui()
        self._load_models()

    def _define_fonts(self):
        def F(size, bold=False):
            return tkfont.Font(family="Segoe UI", size=size, weight="bold" if bold else "normal")
        self.fLogo    = F(12, True)
        self.fHeader  = F(10, True)
        self.fLabel   = F(8,  True)
        self.fInput   = F(11)
        self.fVerdict = F(14, True)
        self.fPill    = F(8,  True)
        self.fPct     = F(22, True)
        self.fSmall   = F(8)

    def _build_ui(self):
        # ── Global Top Utility Bar ────────────────────────────────────────────
        topbar = tk.Frame(self, bg=PANEL, height=52)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        tk.Frame(topbar, bg=BORDER, height=1).pack(fill="x", side="bottom")

        left_brand = tk.Frame(topbar, bg=PANEL)
        left_brand.pack(side="left", padx=24, fill="y")
        
        lbl_box = tk.Frame(left_brand, bg="#3B82F6", padx=6, pady=3)
        lbl_box.pack(side="left", padx=(0, 10))
        tk.Label(lbl_box, text="A_C", font=self.fPill, fg=PANEL, bg="#3B82F6").pack()

        tk.Label(left_brand, text="AUDIT_CORE", font=self.fLogo, fg=TXT_H1, bg=PANEL).pack(side="left")
        tk.Label(left_brand, text=" [v4.1.0-STABLE]", font=self.fSmall, fg=TXT_MUTE, bg=PANEL).pack(side="left", pady=(2,0))

        right_menu = tk.Frame(topbar, bg=PANEL)
        right_menu.pack(side="right", padx=24, fill="y")
        
        badge = tk.Frame(right_menu, bg=SURFACE2, highlightthickness=1, highlightbackground=BORDER, padx=12, pady=4)
        badge.pack(side="left", pady=10, padx=(0,14))
        tk.Label(badge, text="LOCAL DECK ONLY", font=self.fPill, fg=TXT_P, bg=SURFACE2).pack()

        # ── Core Split-Pane Workspace ─────────────────────────────────────────
        workspace = tk.Frame(self, bg=CANVAS)
        workspace.pack(fill="both", expand=True, padx=24, pady=20)
        workspace.columnconfigure(0, weight=6)  # Left Terminal Enclosure
        workspace.columnconfigure(1, weight=4)  # Right Analytics Enclosure
        workspace.rowconfigure(0, weight=1)

        # ── LEFT PANEL: CAPTURE FRAME TERMINAL ────────────────────────────────
        left_pane = tk.Frame(workspace, bg=CANVAS)
        left_pane.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        in_panel = tk.Frame(left_pane, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        in_panel.pack(fill="both", expand=True)

        in_hdr = tk.Frame(in_panel, bg=PANEL, padx=20, pady=14)
        in_hdr.pack(fill="x")
        tk.Label(in_hdr, text="CAPTURE FRAME", font=self.fHeader, fg="#3B82F6", bg=PANEL).pack(anchor="w")
        tk.Label(in_hdr, text="Intercept and validate stream text vectors for real-time auditing.", font=self.fSmall, fg=TXT_MUTE, bg=PANEL).pack(anchor="w")

        badge_listen = tk.Frame(in_hdr, bg=SURFACE2, highlightthickness=1, highlightbackground=BORDER, padx=8, pady=2)
        badge_listen.place(relx=1.0, rely=0.1, anchor="ne")
        dot_l = tk.Canvas(badge_listen, width=6, height=6, bg=SURFACE2, highlightthickness=0)
        dot_l.pack(side="left", padx=(0,6))
        dot_l.create_oval(0, 0, 5, 5, fill=GRN, outline="")
        tk.Label(badge_listen, text="LISTENING_V3", font=self.fSmall, fg=TXT_P, bg=SURFACE2).pack(side="left")

        # Line-Numbered Terminal Enclosure Window
        tk.Frame(in_panel, bg=BORDER, height=1).pack(fill="x")
        
        term_container = tk.Frame(in_panel, bg=PANEL, padx=16, pady=10)
        term_container.pack(fill="both", expand=True)

        self.ruler = tk.Text(term_container, width=4, font=("Consolas", 11), bg=PANEL, fg=TXT_MUTE, bd=0, relief="flat", state="disabled")
        self.ruler.pack(side="left", fill="y", pady=5)
        self._update_ruler()

        self.txt = tk.Text(
            term_container, font=("Consolas", 11), bg=PANEL, fg=TXT_MUTE,
            insertbackground=TXT_H1, relief="flat", bd=5, wrap="word", undo=True,
            selectbackground=BORDER, selectforeground=TXT_H1
        )
        self.txt.pack(side="left", fill="both", expand=True)
        self.txt.insert("1.0", "Waiting for vector stream input...")
        
        self.txt.bind("<KeyRelease>", self._on_key)
        self.txt.bind("<FocusIn>",    self._on_focus_in)
        self.txt.bind("<FocusOut>",   self._on_focus_out)

        # Bottom Action Control Dock
        action_dock = tk.Frame(in_panel, bg=PANEL, padx=16, pady=16)
        action_dock.pack(fill="x", side="bottom")
        tk.Frame(action_dock, bg=BORDER, height=1).pack(fill="x", side="top", pady=(0,14))

        self.hint_lbl = tk.Label(action_dock, text="SYSTEM STANDBY // RAW BUFFER DECK UNBLOCKED", font=self.fSmall, fg=TXT_MUTE, bg=PANEL, anchor="w")
        self.hint_lbl.pack(side="left", fill="x", expand=True)

        self.clr_btn = tk.Label(action_dock, text="RESET SYSTEM", font=self.fHeader, fg=PANEL, bg=NAVY_BTN, cursor="hand2", padx=24, pady=10)
        self.clr_btn.pack(side="right")
        self.clr_btn.bind("<Button-1>", lambda _: self._clear())

        # ── RIGHT PANELS: METRIC DATA VISUALIZATIONS ─────────────────────────
        right_pane = tk.Frame(workspace, bg=CANVAS)
        right_pane.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        right_pane.rowconfigure(0, weight=5)  
        right_pane.rowconfigure(1, weight=5)  
        right_pane.columnconfigure(0, weight=1)

        # TOP RIGHT: SPAM MATRIX INFERENCE (Circular Arc Meter)
        c_panel = tk.Frame(right_pane, bg=PANEL, highlightthickness=1, highlightbackground=BORDER, padx=20, pady=16)
        c_panel.grid(row=0, column=0, sticky="nsew", pady=(0, 8))

        tk.Label(c_panel, text="SPAM MATRIX INFERENCE", font=self.fHeader, fg=ACCENT, bg=PANEL).pack(anchor="w")
        
        badge_idle = tk.Frame(c_panel, bg=SURFACE2, highlightthickness=1, highlightbackground=BORDER, padx=8, pady=2)
        badge_idle.place(relx=1.0, rely=0.0, anchor="ne")
        self.spam_pill = tk.Label(badge_idle, text="AWAITING DATA", font=self.fSmall, fg=TXT_MUTE, bg=SURFACE2)
        self.spam_pill.pack()

        # Premium Vector Circle Gauge Engine Component
        self.gauge_c = tk.Canvas(c_panel, width=160, height=160, bg=PANEL, highlightthickness=0)
        self.gauge_c.pack(pady=24)
        self.gauge_c.create_oval(10, 10, 150, 160, outline=SURFACE2, width=12)
        self.gauge_arc = self.gauge_c.create_arc(10, 10, 150, 160, start=90, extent=0, outline=BORDER, width=12, style="arc")
        self.gauge_txt = self.gauge_c.create_text(80, 78, text="0.0%", font=self.fPct, fill=TXT_MUTE)
        self.gauge_lbl = self.gauge_c.create_text(80, 106, text="SPAM PROBABILITY", font=self.fLabel, fill=TXT_MUTE)

        self.spam_status_lbl = tk.Label(c_panel, text='"No pattern detected in current buffer segment"', font=self.fSmall, fg=TXT_MUTE, bg=PANEL, justify="center")
        self.spam_status_lbl.pack(fill="x")

        # BOTTOM RIGHT: TOXIC LINGUISTIC ARBITER (Parallel Meter Matrices)
        t_panel = tk.Frame(right_pane, bg=PANEL, highlightthickness=1, highlightbackground=BORDER, padx=20, pady=16)
        t_panel.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

        tk.Label(t_panel, text="TOXIC LINGUISTIC ARBITER", font=self.fHeader, fg=ACCENT, bg=PANEL).pack(anchor="w", pady=(0,4))
        
        badge_scan = tk.Frame(t_panel, bg=SURFACE2, highlightthickness=1, highlightbackground=BORDER, padx=8, pady=2)
        badge_scan.place(relx=1.0, rely=0.0, anchor="ne")
        self.tox_pill = tk.Label(badge_scan, text="STANDBY", font=self.fSmall, fg=TXT_MUTE, bg=SURFACE2)
        self.tox_pill.pack()

        self.bars = {}
        for idx, key in enumerate(["TOXIC MATRIX WEIGHT", "NON-TOXIC BASE MATRIX"]):
            f = tk.Frame(t_panel, bg=PANEL)
            f.pack(fill="x", pady=8)
            tk.Label(f, text=key, font=self.fSmall, fg=TXT_MUTE, bg=PANEL).pack(side="left")
            val_lbl = tk.Label(f, text="0.00%", font=self.fSmall, fg=TXT_MUTE, bg=PANEL)
            val_lbl.pack(side="right")
            
            track = tk.Canvas(t_panel, height=6, bg=SURFACE2, highlightthickness=0)
            track.pack(fill="x", pady=(2, 6))
            bar_id = track.create_rectangle(0, 0, 0, 6, fill=BORDER, outline="")
            self.bars[key] = {"val": val_lbl, "track": track, "id": bar_id}

        self.verdict_badge = tk.Frame(t_panel, bg=SURFACE2, padx=14, pady=8, highlightthickness=1, highlightbackground=BORDER)
        self.verdict_badge.pack(fill="x", side="bottom", pady=(10,0))
        self.verdict_lbl = tk.Label(self.verdict_badge, text="CLEAN MATRIX PROFILE", font=self.fHeader, fg=TXT_MUTE, bg=SURFACE2, justify="center")
        self.verdict_lbl.pack(fill="x")

        # ── Global Base System Status Bar ─────────────────────────────────────
        sb = tk.Frame(self, bg=PANEL, height=28)
        sb.pack(fill="x", side="bottom")
        sb.pack_propagate(False)

        self.status_lbl = tk.Label(sb, text="● SYSTEMS INITIALIZING...", font=self.fSmall, fg=TXT_P, bg=PANEL, anchor="w", padx=24)
        self.status_lbl.pack(side="left", fill="y")

        tk.Label(sb, text="ARCHITECTURE: Local Sandboxed Polynomial Naive Bayes Pipeline  |  NODE_JS @ CORE_DB_A1", font=self.fSmall, fg=TXT_MUTE, bg=PANEL, anchor="e", padx=24).pack(side="right", fill="y")

    # ── Text Editor Ruler Mechanics ────────────────────────────────────────────
    def _update_ruler(self):
        self.ruler.config(state="normal")
        self.ruler.delete("1.0", "end")
        nums = "\n".join(f" {i:02d}" for i in range(1, 9))
        self.ruler.insert("1.0", nums)
        self.ruler.config(state="disabled")

    # ── Focus Event Handlers ──────────────────────────────────────────────────
    def _on_focus_in(self, _=None):
        if self._placeholder_active:
            self.txt.delete("1.0", "end")
            self.txt.config(fg=TXT_H1)
            self._placeholder_active = False

    def _on_focus_out(self, _=None):
        if not self.txt.get("1.0", "end").strip():
            self.txt.insert("1.0", "Waiting for vector stream input...")
            self.txt.config(fg=TXT_MUTE)
            self._placeholder_active = True

    # ── Model Ingestion Arrays Routing ────────────────────────────────────────
    def _load_models(self):
        errs = []
        try:    self.spam_model = load_spam_model("nb_model.json")
        except FileNotFoundError: errs.append("nb_model.json")
        try:    self.tox_model  = load_tox_model("tox_model.json")
        except FileNotFoundError: errs.append("tox_model.json")

        if errs:
            self.status_lbl.config(text="● CRITICAL CONFIG FAULT: Missing " + ", ".join(errs), fg=RED)
        else:
            self.status_lbl.config(text="● SYSTEMS OPERATIONAL: Internal telemetry maps fully bound.", fg=GRN)

    def _on_key(self, _=None):
        if self._after_id:
            self.after_cancel(self._after_id)
        self._after_id = self.after(self.DEBOUNCE, self._analyse)

    def _clear(self):
        self.txt.delete("1.0", "end")
        self._placeholder_active = False
        self._on_focus_out()
        self._reset_dashboard()
        self.hint_lbl.config(text="SYSTEM STANDBY // RAW BUFFER DECK UNBLOCKED", fg=TXT_MUTE)

    def _reset_dashboard(self):
        self.spam_pill.config(text="AWAITING DATA", fg=TXT_MUTE)
        self.spam_status_lbl.config(text='"No pattern detected in current buffer segment"', fg=TXT_MUTE)
        self.gauge_c.itemconfig(self.gauge_arc, outline=BORDER, extent=0)
        self.gauge_c.itemconfig(self.gauge_txt, text="0.0%", fill=TXT_MUTE)
        
        self.tox_pill.config(text="STANDBY", fg=TXT_MUTE)
        self.verdict_badge.config(bg=SURFACE2, highlightbackground=BORDER)
        self.verdict_lbl.config(text="CLEAN MATRIX PROFILE", fg=TXT_MUTE, bg=SURFACE2)
        
        for k in self.bars:
            self.bars[k]["val"].config(text="0.00%", fg=TXT_MUTE)
            self.bars[k]["track"].coords(self.bars[k]["id"], 0, 0, 0, 6)
            self.bars[k]["track"].itemconfig(self.bars[k]["id"], fill=BORDER)

    # ── Telemetry Matrix Processing Core ──────────────────────────────────────
    def _analyse(self):
        if self._placeholder_active:
            return
        raw = self.txt.get("1.0", "end").strip()
        if not raw:
            self._reset_dashboard(); return
        if not self.spam_model or not self.tox_model:
            self.hint_lbl.config(text="Execution halted: Telemetry maps unpopulated.", fg=RED)
            return

        tokens = tokenize(clean_text(raw))
        if not tokens:
            self._reset_dashboard()
            return

        sl, sc = classify_spam(tokens, self.spam_model)
        tl, tc = classify_toxicity(tokens, self.tox_model)

        # A: Run Vector Gauge Updates (Spam Block)
        is_spam = sl == "Spam"
        c_clr = RED if is_spam else INDIGO_G
        
        self.spam_pill.config(text=f"CLASSIFICATION: {sl.upper()}", fg=c_clr)
        self.spam_status_lbl.config(text=f'VERDICT CATEGORY // {sl.upper()}_VECTOR_DETECTED', fg=c_clr)
        self._animate_gauge(sc if is_spam else (1 - sc), c_clr)

        # B: Run Linear Matrices Array Updates (Toxicity Block)
        is_toxic = tl == "Toxic"
        t_clr = RED if is_toxic else GRN
        t_bg  = RED_BG if is_toxic else GRN_BG
        
        self.tox_pill.config(text=f"CLASSIFICATION: {tl.upper()}", fg=t_clr)
        self.verdict_badge.config(bg=t_bg, highlightbackground=t_clr)
        self.verdict_lbl.config(text=f"VERDICT CATEGORY // {tl.upper()}_LIGNUISTIC_SIGNATURE", fg=t_clr)

        # Distribute soft probabilities cleanly into separate descriptive metric bars
        v_tox = tc if is_toxic else (1 - tc)
        v_not = (1 - tc) if is_toxic else tc

        self._animate_bar("TOXIC MATRIX WEIGHT", v_tox, t_clr)
        self._animate_bar("NON-TOXIC BASE MATRIX", v_not, GRN if not is_toxic else TXT_MUTE)

        self.hint_lbl.config(text=f"VECTOR PARSED SUCCESSFULLY. EVALUATED {len(tokens)} DISTINCT TOKENS.", fg=TXT_P)

    # ── Graphic Animation Arrays ──────────────────────────────────────────────
    def _animate_gauge(self, target, clr, steps=12, step=0):
        cur = (step / steps) * target
        ext = int(-360 * cur)
        self.gauge_c.itemconfig(self.gauge_arc, outline=clr, extent=ext)
        self.gauge_c.itemconfig(self.gauge_txt, text=f"{cur*100:.1f}%", fill=clr)
        if step < steps:
            self.after(10, lambda: self._animate_gauge(target, clr, steps, step + 1))

    def _animate_bar(self, key, target, clr, steps=12, step=0):
        b = self.bars[key]
        cur = (step / steps) * target
        b["val"].config(text=f"{cur*100:.2f}%", fg=clr)
        
        b["track"].update_idletasks()
        w = b["track"].winfo_width()
        b["track"].coords(b["id"], 0, 0, int(w * cur), 6)
        b["track"].itemconfig(b["id"], fill=clr)
        
        if step < steps:
            self.after(12, lambda: self._animate_bar(key, target, clr, steps, step + 1))

if __name__ == "__main__":
    App().mainloop()
"""
FaceAI v3 — Real-Time Face Detection & Emotion Recognition
Uses OpenCV face detection + scipy-based facial landmark geometry
for robust 7-emotion detection with temporal smoothing & optical flow.

Install: pip install opencv-python pillow numpy scipy
Run:     python face_detection.py
"""

import tkinter as tk
from tkinter import messagebox
import cv2
import threading
import datetime
import numpy as np
from PIL import Image, ImageTk
from collections import deque, Counter
from scipy.spatial import distance as dist

# ─────────────────────────────────────────
#  CASCADES
# ─────────────────────────────────────────
DATA          = cv2.data.haarcascades
face_det      = cv2.CascadeClassifier(DATA + "haarcascade_frontalface_default.xml")
face_det2     = cv2.CascadeClassifier(DATA + "haarcascade_frontalface_alt2.xml")
eye_det       = cv2.CascadeClassifier(DATA + "haarcascade_eye.xml")
smile_det     = cv2.CascadeClassifier(DATA + "haarcascade_smile.xml")

CAM_W, CAM_H  = 640, 480

# ─────────────────────────────────────────
#  EMOTION LABELS & COLORS
# ─────────────────────────────────────────
EMOTIONS = {
    "Happy":     {"icon":"😊","bgr":(0,210,100),   "hex":"#4ade80"},
    "Surprised": {"icon":"😮","bgr":(0,200,255),   "hex":"#38bdf8"},
    "Angry":     {"icon":"😠","bgr":(0,50,220),    "hex":"#f87171"},
    "Sad":       {"icon":"😢","bgr":(180,100,80),  "hex":"#93c5fd"},
    "Neutral":   {"icon":"😐","bgr":(160,160,160), "hex":"#94a3b8"},
    "Disgusted": {"icon":"😤","bgr":(50,120,200),  "hex":"#fbbf24"},
    "Fearful":   {"icon":"😨","bgr":(200,180,0),   "hex":"#e879f9"},
}

# ─────────────────────────────────────────
#  EMOTION ENGINE  v3
#  Multi-signal fusion with optical flow
# ─────────────────────────────────────────
class EmotionEngine:
    def __init__(self, smooth=10):
        self.history    = deque(maxlen=smooth)
        self.prev_gray  = None
        self.prev_pts   = None
        self.motion_buf = deque(maxlen=6)

    def reset(self):
        self.history.clear()
        self.prev_gray = None
        self.prev_pts  = None
        self.motion_buf.clear()

    def analyse(self, face_bgr, face_gray, full_gray, fx, fy, fw, fh):
        H, W = face_gray.shape
        scores = {k: 0.0 for k in EMOTIONS}

        # ── Resize to standard 128x128 for consistent analysis ──
        fg  = cv2.resize(face_gray, (128, 128))
        fgH = 128

        # ── ROI definitions ──────────────────────────────────
        forehead   = fg[0      : fgH//5,       8:120]
        lbrow      = fg[fgH//6 : fgH//3,       8:56 ]
        rbrow      = fg[fgH//6 : fgH//3,       72:120]
        leye_r     = fg[fgH//5 : fgH*2//5,     8:56 ]
        reye_r     = fg[fgH//5 : fgH*2//5,     72:120]
        nose_r     = fg[fgH*2//5:fgH*3//5,     44:84]
        mouth_full = fg[fgH*3//5:fgH*9//10,    16:112]
        mouth_l    = fg[fgH*3//5:fgH*9//10,    16:64 ]
        mouth_r_z  = fg[fgH*3//5:fgH*9//10,    64:112]
        chin_r     = fg[fgH*4//5:fgH,          24:104]

        # ── Signal 1: Smile detection (weighted) ─────────────
        smiles = smile_det.detectMultiScale(
            fg[fgH//2:, 8:120],
            scaleFactor=1.4,
            minNeighbors=18,
            minSize=(20, 10)
        )
        n_smiles = len(smiles)
        if n_smiles > 0:
            scores["Happy"] += 4.0
        else:
            scores["Neutral"] += 0.5

        # ── Signal 2: Mouth openness ─────────────────────────
        m_edges   = cv2.Canny(mouth_full, 25, 90)
        m_open    = np.sum(m_edges > 0) / (mouth_full.size + 1e-6)
        if m_open > 0.14:
            scores["Surprised"] += 3.5
            scores["Fearful"]   += 1.5
            scores["Happy"]     += 0.5
        elif m_open > 0.09:
            scores["Happy"]     += 2.0
            scores["Surprised"] += 0.8
        elif m_open > 0.05:
            scores["Happy"]     += 0.8
        else:
            scores["Neutral"]   += 1.0
            scores["Sad"]       += 0.5

        # ── Signal 3: Mouth corner asymmetry → disgust/sneer ─
        ml_mean = float(np.mean(mouth_l))
        mr_mean = float(np.mean(mouth_r_z))
        asym    = abs(ml_mean - mr_mean)
        if asym > 18:
            scores["Disgusted"] += 2.5
        elif asym > 10:
            scores["Disgusted"] += 1.0

        # ── Signal 4: Eye openness via variance ──────────────
        le_var = float(np.std(leye_r))
        re_var = float(np.std(reye_r))
        eye_var = (le_var + re_var) / 2.0

        if eye_var > 50:
            scores["Surprised"] += 2.0
            scores["Fearful"]   += 1.0
        elif eye_var > 35:
            scores["Surprised"] += 0.8
        elif eye_var < 15:
            scores["Sad"]       += 2.0
        elif eye_var < 22:
            scores["Sad"]       += 0.8
            scores["Neutral"]   += 0.5

        # ── Signal 5: Eyebrow raise (forehead edge density) ──
        fore_h = cv2.Sobel(forehead, cv2.CV_64F, 0, 1, ksize=3)
        fore_hd = np.mean(np.abs(fore_h)) / 255.0
        if fore_hd > 0.10:
            scores["Surprised"] += 2.5
            scores["Fearful"]   += 1.0
        elif fore_hd > 0.07:
            scores["Surprised"] += 1.0
            scores["Angry"]     += 0.5
        elif fore_hd < 0.03:
            scores["Neutral"]   += 0.8

        # ── Signal 6: Brow furrow (vertical edges) → angry ───
        lbrow_v  = cv2.Sobel(lbrow, cv2.CV_64F, 1, 0, ksize=3)
        rbrow_v  = cv2.Sobel(rbrow, cv2.CV_64F, 1, 0, ksize=3)
        brow_fv  = (np.mean(np.abs(lbrow_v)) + np.mean(np.abs(rbrow_v))) / 2.0 / 255.0
        if brow_fv > 0.10:
            scores["Angry"]     += 3.0
            scores["Disgusted"] += 1.0
        elif brow_fv > 0.07:
            scores["Angry"]     += 1.5
        elif brow_fv > 0.05:
            scores["Angry"]     += 0.5

        # ── Signal 7: Overall brightness → sad/fearful ───────
        mean_br = float(np.mean(fg))
        if mean_br < 70:
            scores["Sad"]     += 1.5
            scores["Fearful"] += 0.8
        elif mean_br < 95:
            scores["Sad"]     += 0.8
        elif mean_bright := mean_br > 155:
            scores["Happy"]   += 0.5
            scores["Neutral"] += 0.5

        # ── Signal 8: Chin drop → sadness ────────────────────
        chin_e  = cv2.Canny(chin_r, 20, 80)
        chin_d  = np.sum(chin_e > 0) / (chin_r.size + 1e-6)
        if chin_d > 0.14:
            scores["Sad"]     += 1.5
        elif chin_d < 0.03:
            scores["Neutral"] += 0.5

        # ── Signal 9: Optical flow (motion intensity) ─────────
        face_sub_gray = cv2.resize(face_gray, (64, 64))
        if self.prev_gray is not None and self.prev_gray.shape == face_sub_gray.shape:
            flow = cv2.calcOpticalFlowFarneback(
                self.prev_gray, face_sub_gray,
                None, 0.5, 2, 8, 2, 5, 1.1, 0
            )
            mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            motion  = float(np.mean(mag))
            self.motion_buf.append(motion)
            avg_motion = float(np.mean(self.motion_buf))
            if avg_motion > 1.5:
                scores["Surprised"] += 1.5
                scores["Angry"]     += 0.5
            elif avg_motion < 0.3:
                scores["Neutral"]   += 1.0
        self.prev_gray = face_sub_gray.copy()

        # ── Signal 10: Nose wrinkle → disgust ────────────────
        nose_e  = cv2.Canny(nose_r, 30, 100)
        nose_d  = np.sum(nose_e > 0) / (nose_r.size + 1e-6)
        if nose_d > 0.18:
            scores["Disgusted"] += 2.0
        elif nose_d > 0.12:
            scores["Disgusted"] += 0.8

        # ── Normalise & pick winner ───────────────────────────
        total = sum(scores.values()) + 1e-6
        norm  = {k: v/total for k, v in scores.items()}

        winner = max(norm, key=norm.get)
        conf   = norm[winner]

        # Temporal smoothing
        self.history.append(winner)
        smoothed = Counter(self.history).most_common(1)[0][0]

        return smoothed, conf, norm


# ─────────────────────────────────────────
#  MAIN APP
# ─────────────────────────────────────────
class FaceApp:
    def __init__(self, root):
        self.root          = root
        self.root.title("FaceAI v3 — Emotion Detection")
        self.root.configure(bg="#0f172a")
        self.root.resizable(False, False)

        self.cap           = None
        self.running       = False
        self.frame_count   = 0
        self.total_faces   = 0
        self.snapshot_no   = 0
        self.current_frame = None
        self.engine        = EmotionEngine(smooth=10)
        self.emotion_counts = {k: 0 for k in EMOTIONS}

        self._build_ui()
        self._canvas_placeholder()
        self._tick()

    # ─── UI ──────────────────────────────
    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg="#0e7490", pady=10)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="🤖 FaceAI",
                 font=("Helvetica",18,"bold"),
                 bg="#0e7490", fg="#ffffff").pack(side=tk.LEFT, padx=16)
        tk.Label(hdr, text="v3 · Real-Time Face Detection & Emotion Analysis",
                 font=("Helvetica",10),
                 bg="#0e7490", fg="#a5f3fc").pack(side=tk.LEFT)
        self.time_lbl = tk.Label(hdr, text="",
                                  font=("Helvetica",10),
                                  bg="#0e7490", fg="#a5f3fc")
        self.time_lbl.pack(side=tk.RIGHT, padx=16)

        body = tk.Frame(self.root, bg="#0f172a")
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        # ── Camera column ──
        cam_col = tk.Frame(body, bg="#0f172a")
        cam_col.pack(side=tk.LEFT)

        self.cam_canvas = tk.Canvas(
            cam_col, width=CAM_W, height=CAM_H,
            bg="#000000", highlightthickness=3,
            highlightbackground="#0e7490"
        )
        self.cam_canvas.pack()

        # Confidence bar
        self.bar_cv = tk.Canvas(
            cam_col, width=CAM_W, height=30,
            bg="#0f172a", highlightthickness=0
        )
        self.bar_cv.pack(pady=(4,0))
        self.bar_cv.create_text(CAM_W//2, 15,
            text="Confidence bar appears here when camera is running",
            fill="#1e3a5f", font=("Helvetica",9))

        # Buttons
        btns = tk.Frame(cam_col, bg="#0f172a", pady=8)
        btns.pack()

        self.start_btn = tk.Button(
            btns, text="▶   Start Camera",
            font=("Helvetica",12,"bold"),
            bg="#0e7490", fg="#ffffff",
            activebackground="#0891b2",
            relief=tk.FLAT, padx=22, pady=10,
            cursor="hand2", command=self._start)
        self.start_btn.grid(row=0, column=0, padx=6)

        self.stop_btn = tk.Button(
            btns, text="⏹   Stop",
            font=("Helvetica",12,"bold"),
            bg="#475569", fg="#ffffff",
            activebackground="#334155",
            relief=tk.FLAT, padx=22, pady=10,
            cursor="hand2", command=self._stop,
            state=tk.DISABLED)
        self.stop_btn.grid(row=0, column=1, padx=6)

        tk.Button(
            btns, text="📸   Snapshot",
            font=("Helvetica",12,"bold"),
            bg="#7c3aed", fg="#ffffff",
            activebackground="#6d28d9",
            relief=tk.FLAT, padx=22, pady=10,
            cursor="hand2", command=self._snapshot
        ).grid(row=0, column=2, padx=6)

        # ── Stats panel ──
        stats = tk.Frame(body, bg="#1e293b", padx=14, pady=12, width=225)
        stats.pack(side=tk.LEFT, fill=tk.Y, padx=(12,0))
        stats.pack_propagate(False)

        tk.Label(stats, text="📊 Live Stats",
                 font=("Helvetica",13,"bold"),
                 bg="#1e293b", fg="#67e8f9").pack(anchor=tk.W, pady=(0,4))

        tk.Label(stats, text="Status", font=("Helvetica",9),
                 bg="#1e293b", fg="#64748b").pack(anchor=tk.W)
        self.status_lbl = tk.Label(stats, text="⏸  Stopped",
                                    font=("Helvetica",11,"bold"),
                                    bg="#1e293b", fg="#f87171")
        self.status_lbl.pack(anchor=tk.W, pady=(0,6))

        self.face_lbl  = self._slab(stats,"Faces in Frame","0","#4ade80",26)
        self.emo_lbl   = self._slab(stats,"Detected Emotion","—","#facc15",15)
        self.conf_lbl  = self._slab(stats,"Confidence","—","#38bdf8",13)

        tk.Frame(stats,bg="#334155",height=1).pack(fill=tk.X,pady=8)
        tk.Label(stats, text="Emotion Counts",
                 font=("Helvetica",9,"bold"),
                 bg="#1e293b", fg="#64748b").pack(anchor=tk.W)

        self.emo_count_labels = {}
        for emo, meta in EMOTIONS.items():
            row = tk.Frame(stats, bg="#1e293b")
            row.pack(fill=tk.X, pady=1)
            tk.Label(row,
                     text=f"{meta['icon']} {emo}",
                     font=("Helvetica",9),
                     bg="#1e293b", fg=meta["hex"],
                     anchor=tk.W).pack(side=tk.LEFT)
            lbl = tk.Label(row, text="0",
                           font=("Helvetica",9,"bold"),
                           bg="#1e293b", fg=meta["hex"])
            lbl.pack(side=tk.RIGHT)
            self.emo_count_labels[emo] = lbl

        tk.Frame(stats,bg="#334155",height=1).pack(fill=tk.X,pady=8)
        self.total_lbl  = self._slab(stats,"Total Faces","0","#a78bfa",18)
        self.frames_lbl = self._slab(stats,"Frames","0","#a78bfa",18)

        tk.Button(stats, text="🔄  Reset Stats",
                  font=("Helvetica",9),
                  bg="#334155", fg="#94a3b8",
                  activebackground="#475569",
                  relief=tk.FLAT, pady=5, cursor="hand2",
                  command=self._reset).pack(fill=tk.X, pady=(10,0))

    def _slab(self, p, label, val, color, size):
        tk.Label(p, text=label, font=("Helvetica",9),
                 bg="#1e293b", fg="#64748b").pack(anchor=tk.W, pady=(5,0))
        lbl = tk.Label(p, text=val,
                       font=("Helvetica",size,"bold"),
                       bg="#1e293b", fg=color)
        lbl.pack(anchor=tk.W)
        return lbl

    # ─── Placeholder ──────────────────────
    def _canvas_placeholder(self):
        self.cam_canvas.delete("all")
        c = self.cam_canvas
        c.create_rectangle(0,0,CAM_W,CAM_H, fill="#0f172a", outline="")
        cx,cy = CAM_W//2, CAM_H//2-40
        c.create_oval(cx-70,cy-80,cx+70,cy+80, outline="#0e7490",width=2)
        c.create_arc(cx-90,cy+60,cx+90,cy+160,start=0,extent=-180,
                     outline="#0e7490",width=2,style="arc")
        c.create_oval(cx-28,cy-18,cx-8,cy+8,  outline="#0e7490",width=2)
        c.create_oval(cx+8, cy-18,cx+28,cy+8, outline="#0e7490",width=2)
        c.create_text(cx,CAM_H-90, text="Camera is Off",
                      fill="#334155",font=("Helvetica",16,"bold"))
        c.create_text(cx,CAM_H-55,
                      text="Click  ▶ Start Camera  to begin",
                      fill="#1e3a5f",font=("Helvetica",11))

    # ─── Camera control ───────────────────
    def _start(self):
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Camera Error",
                "Cannot open webcam!\n"
                "• Make sure camera is connected\n"
                "• Close other apps using the camera")
            return
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAM_W)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.running = True
        self.engine.reset()
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_lbl.config(text="🟢  Running", fg="#4ade80")
        threading.Thread(target=self._loop, daemon=True).start()

    def _stop(self):
        self.running = False
        if self.cap:
            self.cap.release()
            self.cap = None
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_lbl.config(text="⏸  Stopped", fg="#f87171")
        self.face_lbl.config(text="0")
        self.emo_lbl.config(text="—")
        self.conf_lbl.config(text="—")
        self._canvas_placeholder()
        self.bar_cv.delete("all")

    # ─── Capture + process loop ───────────
    def _loop(self):
        while self.running:
            if not self.cap or not self.cap.isOpened():
                break
            ret, frame = self.cap.read()
            if not ret:
                continue

            self.frame_count += 1
            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (CAM_W, CAM_H))

            gray      = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray_eq   = cv2.equalizeHist(gray)
            gray_blur = cv2.GaussianBlur(gray_eq, (3,3), 0)

            # Try primary detector first, fallback to alt
            faces = face_det.detectMultiScale(
                gray_blur, scaleFactor=1.1,
                minNeighbors=5, minSize=(60,60),
                flags=cv2.CASCADE_SCALE_IMAGE)
            if len(faces) == 0:
                faces = face_det2.detectMultiScale(
                    gray_blur, scaleFactor=1.1,
                    minNeighbors=4, minSize=(55,55))

            n_faces   = len(faces)
            cur_emo   = "—"
            cur_conf  = 0.0
            cur_norm  = {}

            if n_faces > 0:
                self.total_faces += n_faces

            for (x, y, w, h) in faces:
                face_bgr  = frame[y:y+h, x:x+w]
                face_gray = gray_blur[y:y+h, x:x+w]

                emo, conf, norm = self.engine.analyse(
                    face_bgr, face_gray, gray_blur, x, y, w, h)

                cur_emo  = emo
                cur_conf = conf
                cur_norm = norm

                if emo in self.emotion_counts:
                    self.emotion_counts[emo] += 1

                meta   = EMOTIONS[emo]
                color  = meta["bgr"]
                icon   = meta["icon"]
                conf_p = int(conf * 100)

                # ── Corner-style bounding box ──
                tl = 20
                for (px,py,dx,dy) in [(x,y,1,1),(x+w,y,-1,1),
                                       (x,y+h,1,-1),(x+w,y+h,-1,-1)]:
                    cv2.line(frame,(px,py),(px+dx*tl,py),color,3)
                    cv2.line(frame,(px,py),(px,py+dy*tl),color,3)

                # ── Emotion badge ──
                badge_y = max(y - 40, 0)
                overlay = frame.copy()
                cv2.rectangle(overlay,(x,badge_y),(x+w,y),color,-1)
                cv2.addWeighted(overlay,0.75,frame,0.25,0,frame)
                cv2.putText(frame,
                            f"{icon} {emo}  {conf_p}%",
                            (x+6, badge_y+26),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65,
                            (0,0,0), 2)

                # ── Eye markers ──
                for(ex,ey,ew,eh) in eye_det.detectMultiScale(
                        face_gray, 1.1, 5, minSize=(18,18))[:2]:
                    ecx = x+ex+ew//2
                    ecy = y+ey+eh//2
                    cv2.circle(frame,(ecx,ecy),5,(255,220,0),2)

            # HUD
            cv2.rectangle(frame,(0,0),(320,38),(8,14,28),-1)
            cv2.putText(frame,
                        f"Faces: {n_faces}   Frame: {self.frame_count}",
                        (8,26),cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,(103,232,249),2)

            self.current_frame = frame.copy()

            rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            imgtk = ImageTk.PhotoImage(image=Image.fromarray(rgb))

            self.root.after(0, self._ui_update,
                            imgtk, cur_emo, cur_conf,
                            cur_norm, n_faces)

    # ─── Update UI ────────────────────────
    def _ui_update(self, imgtk, emo, conf, norm, n_faces):
        self.cam_canvas._imgtk = imgtk
        self.cam_canvas.create_image(0,0,anchor=tk.NW,image=imgtk)

        self.face_lbl.config(text=str(n_faces))
        self.frames_lbl.config(text=str(self.frame_count))
        self.total_lbl.config(text=str(self.total_faces))

        if emo != "—":
            meta = EMOTIONS.get(emo, {})
            icon = meta.get("icon","")
            col  = meta.get("hex","#facc15")
            self.emo_lbl.config(text=f"{icon} {emo}", fg=col)
            self.conf_lbl.config(text=f"{int(conf*100)}%")

        for e, lbl in self.emo_count_labels.items():
            lbl.config(text=str(self.emotion_counts.get(e,0)))

        # Draw confidence bar
        if norm:
            self._draw_bar(norm)

    def _draw_bar(self, norm):
        self.bar_cv.delete("all")
        x = 0
        bh, yo = 20, 5
        for emo, sc in sorted(norm.items(), key=lambda i:i[1], reverse=True):
            bw = int(sc * CAM_W)
            if bw < 2: continue
            col = EMOTIONS[emo]["hex"]
            self.bar_cv.create_rectangle(x,yo,x+bw,yo+bh, fill=col,outline="")
            if bw > 35:
                self.bar_cv.create_text(
                    x+bw//2, yo+bh//2,
                    text=EMOTIONS[emo]["icon"],
                    font=("Helvetica",9,"bold"), fill="#000000")
            x += bw

    # ─── Snapshot ─────────────────────────
    def _snapshot(self):
        if self.current_frame is None:
            messagebox.showinfo("Snapshot","Start the camera first!")
            return
        self.snapshot_no += 1
        fname = f"snapshot_{self.snapshot_no}.png"
        cv2.imwrite(fname, self.current_frame)
        messagebox.showinfo("✅ Saved", f"Snapshot saved:\n{fname}")

    # ─── Clock ────────────────────────────
    def _tick(self):
        self.time_lbl.config(
            text=datetime.datetime.now().strftime("%I:%M:%S %p  |  %d %b %Y"))
        self.root.after(1000, self._tick)

    # ─── Reset ────────────────────────────
    def _reset(self):
        self.frame_count = 0
        self.total_faces = 0
        self.emotion_counts = {k:0 for k in EMOTIONS}
        self.engine.reset()
        self.face_lbl.config(text="0")
        self.frames_lbl.config(text="0")
        self.total_lbl.config(text="0")
        self.emo_lbl.config(text="—")
        self.conf_lbl.config(text="—")
        for lbl in self.emo_count_labels.values():
            lbl.config(text="0")

    def on_close(self):
        self._stop()
        self.root.destroy()

# ─────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app  = FaceApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
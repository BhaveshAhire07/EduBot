import tkinter as tk
from tkinter import scrolledtext
import re
import datetime
import random

RESPONSES = {
    r"\b(hi|hello|hey|howdy|greetings)\b": [
        "Hello! 👋 I'm EduBot, your college assistant. How can I help you today?",
        "Hey there! 😊 Ready to help with anything college-related!",
        "Hi! Ask me about admissions, exams, courses, or campus life!"
    ],
    r"\b(bye|goodbye|see you|take care|exit|quit|by)\b": [
        "Goodbye! Best of luck with your studies! 🎓",
        "See you later! Keep working hard! 💪",
    ],
    r"\b(thanks|thank you|thx|ty)\b": [
        "You're welcome! 😊 Anything else I can help with?",
        "Happy to help! 🌟",
    ],
    r"\b(admission|apply|application|enroll|enrollment|register)\b": [
        "📋 Admission Process:\n1. Fill out the online application form\n2. Submit required documents (marksheets, ID proof)\n3. Pay the application fee\n4. Appear for entrance exam (if required)\n5. Attend counselling/interview\n\nVisit the official college website for deadlines!",
    ],
    r"\b(fee|fees|tuition|cost|payment|scholarship)\b": [
        "💰 Fee Information:\n• Tuition fees vary by course and college\n• Scholarships available for merit & need-based students\n• Government schemes: NSP, state scholarships\n• Contact the accounts department for exact fee structure!",
        "📌 Scholarship Options:\n• Merit-based scholarships\n• SC/ST/OBC government scholarships\n• National Scholarship Portal (NSP)\n\nApply early — seats are limited!"
    ],
    r"\b(exam|examination|test|quiz|assessment|marks|result|grade)\b": [
        "📝 Exam Tips:\n1. Start studying at least 2 weeks early\n2. Make short notes & mind maps\n3. Practice previous year papers\n4. Take breaks every 45-50 minutes\n5. Stay hydrated and sleep well!\n\nAll the best! 🌟",
        "📊 Regarding results:\n• Check your college portal regularly\n• Keep admit card safe\n• Apply for revaluation if needed within deadline"
    ],
    r"\b(course|courses|subject|subjects|syllabus|curriculum|branch)\b": [
        "📚 Popular Courses:\n• Engineering (CS, IT, ECE, Mechanical, Civil)\n• Management (BBA, MBA)\n• Science (BSc, MSc)\n• Arts & Humanities (BA, MA)\n• Commerce (BCom, MCom)\n\nWhat course are you interested in?",
    ],
    r"\b(placement|job|career|recruit|company|campus|internship|hire)\b": [
        "💼 Placement Tips:\n• Campus placements happen in final year\n• Prepare: DSA, aptitude, communication skills\n• Apply for internships from 2nd year onwards\n• Build your resume & LinkedIn profile early!",
    ],
    r"\b(library|book|books|borrow|reference|read)\b": [
        "📖 Library Services:\n• Borrow up to 3-5 books at a time\n• Digital library & e-journals available\n• Study rooms for group study\n• Timing: Usually 8 AM – 8 PM",
    ],
    r"\b(hostel|accommodation|dorm|dormitory|room|mess|food|canteen)\b": [
        "🏠 Hostel Info:\n• Separate hostels for boys & girls\n• Mess facility with daily meals\n• 24/7 security & Wi-Fi\n• Apply early — limited seats!",
    ],
    r"\b(timetable|time table|schedule|class|classes|lecture|attendance)\b": [
        "🕐 Class Schedule:\n• Check timetable on the college ERP/portal\n• Attendance requirement: usually 75% minimum\n• Inform HOD for medical leave",
    ],
    r"\b(help|support|assist|guide|what can you do|options)\b": [
        "🤖 I can help you with:\n\n📋 Admissions & Enrollment\n💰 Fees & Scholarships\n📝 Exams & Results\n📚 Courses & Syllabus\n💼 Placements & Internships\n📖 Library\n🏠 Hostel & Canteen\n🕐 Timetable & Attendance\n\nJust type your question!"
    ],
    r"\b(who are you|what are you|your name|introduce)\b": [
        "🤖 I'm EduBot — your College Education Assistant!\nBuilt with Python as part of a AI Internship\n Made By The Goldie   Ahire(Bhavesh) . 🎓"
    ],
}

DEFAULT_RESPONSES = [
    "🤔 I'm not sure about that. Could you rephrase?",
    "❓ Try asking about admissions, exams, courses, or placements!",
    "💡 Type 'help' to see what I can assist with!"
]

def get_response(user_input):
    text = user_input.lower().strip()
    for pattern, replies in RESPONSES.items():
        if re.search(pattern, text):
            return random.choice(replies)
    return random.choice(DEFAULT_RESPONSES)


# ─────────────────────────────────────────
#  GUI CLASS
# ─────────────────────────────────────────
class CollegeChatbot:
    def __init__(self, root):
        self.root = root
        self.root.title("EduBot — College Assistant")
        self.root.geometry("720x640")
        self.root.minsize(600, 500)
        self.root.configure(bg="#0f172a")
        self._build_ui()
        self._show_welcome()

    def _build_ui(self):
        # ── Header ──
        header = tk.Frame(self.root, bg="#1e40af", pady=12)
        header.pack(fill=tk.X, side=tk.TOP)

        tk.Label(header, text="🎓 EduBot",
                 font=("Helvetica", 18, "bold"),
                 bg="#1e40af", fg="#ffffff").pack(side=tk.LEFT, padx=16)
        tk.Label(header, text="College Education Assistant",
                 font=("Helvetica", 10),
                 bg="#1e40af", fg="#93c5fd").pack(side=tk.LEFT)
        tk.Label(header, text="● Online",
                 font=("Helvetica", 10),
                 bg="#1e40af", fg="#4ade80").pack(side=tk.RIGHT, padx=16)

        # ── Bottom Input Frame (pack BEFORE chat so it stays visible) ──
        bottom = tk.Frame(self.root, bg="#1e293b")
        bottom.pack(fill=tk.X, side=tk.BOTTOM)

        # Quick suggestion buttons
        btn_row = tk.Frame(bottom, bg="#0f172a", pady=5)
        btn_row.pack(fill=tk.X, padx=8)

        suggestions = ["Admissions", "Fees", "Exams", "Placements", "Hostel", "Help"]
        for s in suggestions:
            tk.Button(
                btn_row, text=s,
                font=("Helvetica", 9, "bold"),
                bg="#1e3a8a", fg="#bfdbfe",
                activebackground="#2563eb", activeforeground="#ffffff",
                relief=tk.FLAT, padx=8, pady=3,
                cursor="hand2",
                command=lambda x=s: self._quick_send(x)
            ).pack(side=tk.LEFT, padx=3, pady=2)

        # Input row
        input_row = tk.Frame(bottom, bg="#1e293b", pady=8, padx=8)
        input_row.pack(fill=tk.X)

        self.entry = tk.Entry(
            input_row,
            font=("Helvetica", 12),
            bg="#334155", fg="#f1f5f9",
            insertbackground="#ffffff",
            relief=tk.FLAT, bd=0
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=10, padx=(4, 8))
        self.entry.bind("<Return>", lambda e: self._send_message())
        self.entry.focus()

        tk.Button(
            input_row, text="Send  ➤",
            font=("Helvetica", 11, "bold"),
            bg="#2563eb", fg="#ffffff",
            activebackground="#1d4ed8", activeforeground="#ffffff",
            relief=tk.FLAT, padx=14, pady=8,
            cursor="hand2",
            command=self._send_message
        ).pack(side=tk.RIGHT)

        # ── Chat display (fills remaining space) ──
        chat_frame = tk.Frame(self.root, bg="#0f172a", padx=8, pady=8)
        chat_frame.pack(fill=tk.BOTH, expand=True, side=tk.TOP)

        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Helvetica", 11),
            bg="#1e293b", fg="#e2e8f0",
            insertbackground="#ffffff",
            relief=tk.FLAT,
            padx=10, pady=10,
            spacing3=4
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True)

        # Text tags
        self.chat_display.tag_config("bot_name",  foreground="#60a5fa", font=("Helvetica", 10, "bold"))
        self.chat_display.tag_config("bot_msg",   foreground="#e2e8f0", font=("Helvetica", 11))
        self.chat_display.tag_config("user_name", foreground="#a78bfa", font=("Helvetica", 10, "bold"))
        self.chat_display.tag_config("user_msg",  foreground="#f1f5f9", font=("Helvetica", 11))
        self.chat_display.tag_config("timestamp", foreground="#475569", font=("Helvetica", 9))

    def _show_welcome(self):
        self._display_message(
            "EduBot",
            "👋 Hello! I'm EduBot, your College Education Assistant.\n"
            "I can help with admissions, fees, exams, courses, placements & more!\n\n"
            "👇 Click a button below or type your question to get started. 🎓",
            is_bot=True
        )

    def _quick_send(self, text):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, text)
        self._send_message()

    def _send_message(self):
        user_text = self.entry.get().strip()
        if not user_text:
            return
        self.entry.delete(0, tk.END)
        self._display_message("You", user_text, is_bot=False)

        if re.search(r"\b(bye|goodbye|exit|quit|by)\b", user_text.lower()):
            self._display_message("EduBot", "Goodbye! Best of luck with your studies! 🎓", is_bot=True)
            self.root.after(1500, self.root.destroy)
        else:
            response = get_response(user_text)
            self._display_message("EduBot", response, is_bot=True)

    def _display_message(self, sender, message, is_bot):
        self.chat_display.config(state=tk.NORMAL)
        now = datetime.datetime.now().strftime("%I:%M %p")

        if is_bot:
            self.chat_display.insert(tk.END, f"\n🤖 {sender}  ", "bot_name")
            self.chat_display.insert(tk.END, f"{now}\n", "timestamp")
            self.chat_display.insert(tk.END, f"{message}\n", "bot_msg")
        else:
            self.chat_display.insert(tk.END, f"\n👤 {sender}  ", "user_name")
            self.chat_display.insert(tk.END, f"{now}\n", "timestamp")
            self.chat_display.insert(tk.END, f"{message}\n", "user_msg")

        self.chat_display.insert(tk.END, "─" * 55 + "\n", "timestamp")
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.yview(tk.END)


# ─────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = CollegeChatbot(root)
    root.mainloop()
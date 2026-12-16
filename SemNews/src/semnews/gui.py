import os
import sys
import threading
import webbrowser
import subprocess
import re
from datetime import datetime
import tkinter as tk
import json
from tkinter import ttk, filedialog, messagebox, scrolledtext
from semnews.cli import run_workflow
from semnews.weekly import generate_weekly_summary

CONFIG_PATH = os.path.abspath(os.path.join(".", "config.json"))

class SettingsBadgeButton(ttk.Frame):
    def __init__(self, parent, bg_color, command=None):
        super().__init__(parent, style="TFrame")
        self.command = command
        
        # 기어 아이콘 (Material Design Base64)
        b64_data = "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAAB7klEQVR4Ae3ZAUQsQRjA8SfdHjkIAN6pAh7cQ+DlKYeiQwiVqgQCBwBAUSeEQgQJiCCKBAQA1SEoSUQnBFQn0n790cKxdr6b1Qz2zw9g18fszdzur6xUy8oKMIihGIPIw9sOIQmO4W0NSIJneFkBIcRAN7yrBDE0AO+aUAwwhR+tDxXkENeGYoAtxJXDGPqRSl14gOAJNfQgaggXEKU6yogqYhUNCB5RgHXLkBYhTrGLEGJhDyf4hLSowarfeIM48o5etN0+xLFDtNU/hBAPlKGqA+cQC6+4/fYKsXCFThg3Z3GzM4wgQFSAEZxZXHcJxq1AlD5QRVJVfECU1mFcJzYhClWYVoUo7CAPdZN4MVw22kyWUxMLsOoPrhNuNAptownXvEMJqVSGxHhDAG1BwiZZQWpNQ2LcoN1uIDFmkFozDgaYRWpVHCyhcaRSCXcOHuJ7/IVVC2g6/hmdh7o8djzayLaRg3HrHh4l1mDckoeHuUXtWejKo+N0HR32u687/+3fdbpzgLbrxTvEkSaKsKoGafGJE+xBLITYxWnM/+8VWFfAIwQNrKKIqDLqEKVLDCOqBzU8QfCALqRSP8YSNpMtiKENxJVDBX340aYUA0zAuwYUA5TgXd2KB7cAL3uGJGjA245U7zqzz6xZWVlfh+obkxXDdbwAAAAASUVORK5CYII="
        # 48x48 이미지를 절반(24x24)으로 부드럽게 축소하여 사용
        self.img_gear = tk.PhotoImage(data=b64_data).subsample(2, 2)
        
        self.lbl_icon = tk.Label(self, image=self.img_gear, bg=bg_color, cursor="hand2")
        self.lbl_icon.pack(padx=2, pady=2)
        self.lbl_icon.bind("<Button-1>", lambda e: self._on_click())
        
        # 뱃지 (Canvas를 활용한 동그란 태그)
        self.badge_canvas = tk.Canvas(self, width=12, height=12, bg=bg_color, highlightthickness=0)
        self.badge = self.badge_canvas.create_oval(2, 2, 11, 11, fill="#ef4444", outline=bg_color, width=1.5)
        # 우측 하단에 뱃지 배치
        self.badge_canvas.place(relx=1.0, rely=1.0, x=0, y=0, anchor="se")
        self.badge_canvas.bind("<Button-1>", lambda e: self._on_click())
        self.badge_canvas.config(cursor="hand2")
        
    def set_status(self, connected: bool):
        color = "#10b981" if connected else "#ef4444"
        self.badge_canvas.itemconfig(self.badge, fill=color)

    def _on_click(self):
        if self.command:
            self.command()


class SemNewsGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("SemNews - KSIA 반도체 뉴스 수집기")
        self.root.geometry("600x550")
        self.root.resizable(False, False)
        
        icon_path = os.path.abspath(os.path.join("review", "icon.ico"))
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception:
                pass
                
        self.bg_color = "#f3f4f6"
        self.card_bg = "#ffffff"
        self.primary_color = "#4f46e5"
        self.text_color = "#1f2937"
        
        self.root.configure(bg=self.bg_color)
        self.saved_html_path = None
        self.is_running = False
        
        self.config = {
            "output_dir": "./news_docs",
            "format": "md",
            "summary": True,
            "sched_hour": "08",
            "sched_minute": "30",
            "gemini_api_key": "",
            "slack_webhook_url": "",
            "slack_auto_send": False
        }
        self._load_config()
        
        self._setup_styles()
        self._create_main_widgets()
        self._check_existing_scheduler()

    def _load_config(self):
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    
                    # 1. Gemini API Key 복호화
                    encrypted_key = data.get("gemini_api_key", "")
                    if encrypted_key:
                        from semnews.security import decrypt_api_key
                        decrypted_key = decrypt_api_key(encrypted_key)
                        data["gemini_api_key"] = decrypted_key
                        
                        if decrypted_key == encrypted_key and decrypted_key.startswith("AIzaSy"):
                            self.config.update(data)
                            self._save_config()
                            return
                            
                    # 2. Slack Webhook URL 복호화
                    encrypted_webhook = data.get("slack_webhook_url", "")
                    if encrypted_webhook:
                        from semnews.security import decrypt_api_key
                        decrypted_webhook = decrypt_api_key(encrypted_webhook)
                        data["slack_webhook_url"] = decrypted_webhook
                            
                    self.config.update(data)
            except Exception:
                pass

    def _save_config(self):
        try:
            config_to_save = self.config.copy()
            raw_key = config_to_save.get("gemini_api_key", "")
            if raw_key:
                from semnews.security import encrypt_api_key
                config_to_save["gemini_api_key"] = encrypt_api_key(raw_key)
                
            raw_webhook = config_to_save.get("slack_webhook_url", "")
            if raw_webhook:
                from semnews.security import encrypt_api_key
                config_to_save["slack_webhook_url"] = encrypt_api_key(raw_webhook)
                
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(config_to_save, f, indent=4)
        except Exception:
            pass

    def _setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        self.style.configure("TFrame", background=self.bg_color)
        self.style.configure("Card.TFrame", background=self.card_bg, relief="flat")
        self.style.configure("TLabel", background=self.card_bg, foreground=self.text_color, font=("Malgun Gothic", 10))
        self.style.configure("Header.TLabel", background=self.bg_color, foreground=self.primary_color, font=("Malgun Gothic", 16, "bold"))
        self.style.configure("Sub.TLabel", background=self.bg_color, foreground="#4b5563", font=("Malgun Gothic", 9))
        self.style.configure("TButton", font=("Malgun Gothic", 10, "bold"), borderwidth=0, focuscolor="none")
        self.style.configure("Primary.TButton", background=self.primary_color, foreground="#ffffff")
        self.style.map("Primary.TButton", background=[("active", "#4338ca")])
        self.style.configure("Secondary.TButton", background="#e5e7eb", foreground=self.text_color)
        self.style.map("Secondary.TButton", background=[("active", "#d1d5db")])
        self.style.configure("Danger.TButton", background="#ef4444", foreground="#ffffff")
        self.style.map("Danger.TButton", background=[("active", "#dc2626")])

    def _create_main_widgets(self):
        # Header Area
        header_frame = ttk.Frame(self.root, padding="20 15 20 5")
        header_frame.pack(fill=tk.X)
        
        title_frame = ttk.Frame(header_frame)
        title_frame.pack(fill=tk.X)
        
        lbl_title = ttk.Label(title_frame, text="KSIA 뉴스 대시보드", style="Header.TLabel")
        lbl_title.pack(side=tk.LEFT)
        
        self.btn_settings = SettingsBadgeButton(title_frame, bg_color=self.bg_color, command=self._open_settings_popup)
        self.btn_settings.pack(side=tk.RIGHT, pady=(0, 2))
        self._update_settings_badge()
        
        lbl_subtitle = ttk.Label(header_frame, text="수집할 날짜를 선택하고 뉴스 크롤링을 시작하세요.", style="Sub.TLabel")
        lbl_subtitle.pack(anchor=tk.W, pady=(2, 0))
        
        # Main Settings Card
        main_card = ttk.Frame(self.root, padding=20, style="Card.TFrame")
        main_card.pack(fill=tk.X, padx=20, pady=10)
        
        lbl_date = ttk.Label(main_card, text="수집 대상 날짜 :")
        lbl_date.grid(row=0, column=0, sticky=tk.W, pady=8)
        
        date_select_frame = ttk.Frame(main_card, style="Card.TFrame")
        date_select_frame.grid(row=0, column=1, sticky=tk.W, pady=8, padx=10)
        
        today = datetime.today()
        current_year = today.year
        self.cb_year = ttk.Combobox(date_select_frame, values=[str(y) for y in range(current_year - 2, current_year + 1)], width=6, state="readonly")
        self.cb_year.set(str(today.year))
        self.cb_year.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(date_select_frame, text="년").pack(side=tk.LEFT, padx=(0, 6))
        
        self.cb_month = ttk.Combobox(date_select_frame, values=[f"{m:02d}" for m in range(1, 13)], width=4, state="readonly")
        self.cb_month.set(f"{today.month:02d}")
        self.cb_month.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(date_select_frame, text="월").pack(side=tk.LEFT, padx=(0, 6))
        
        self.cb_day = ttk.Combobox(date_select_frame, values=[f"{d:02d}" for d in range(1, 32)], width=4, state="readonly")
        self.cb_day.set(f"{today.day:02d}")
        self.cb_day.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(date_select_frame, text="일").pack(side=tk.LEFT, padx=(0, 15))
        
        btn_open_past = ttk.Button(date_select_frame, text="선택 리포트 열기", style="Secondary.TButton", command=self._open_selected_date_report)
        btn_open_past.pack(side=tk.LEFT)
        
        # Options Row
        options_frame = ttk.Frame(main_card, style="Card.TFrame")
        options_frame.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(15, 0))
        
        self.use_ai_var = tk.BooleanVar(value=True)
        chk_ai = ttk.Checkbutton(options_frame, text="AI 요약 및 자동 분류 기능 사용 (Gemini)", variable=self.use_ai_var)
        chk_ai.pack(side=tk.LEFT)
        
        # Buttons Row
        btn_frame = ttk.Frame(self.root, padding="20 5 20 5")
        btn_frame.pack(fill=tk.X)
        
        self.btn_run = ttk.Button(btn_frame, text="뉴스 수집 시작", style="Primary.TButton", width=20, command=self._start_crawling_thread)
        self.btn_run.pack(side=tk.LEFT, padx=(0, 15))
        
        self.btn_open = ttk.Button(btn_frame, text="보고서 확인하기", style="Secondary.TButton", width=20, command=self._open_html_report)
        self.btn_open.pack(side=tk.LEFT)
        self.btn_open.configure(state=tk.DISABLED)
        
        # Log Area
        log_frame = ttk.Frame(self.root, padding="20 10 20 20")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        lbl_log = ttk.Label(log_frame, text="수집 진행 로그", background=self.bg_color, font=("Malgun Gothic", 9, "bold"))
        lbl_log.pack(anchor=tk.W, pady=(0, 5))
        
        self.txt_log = scrolledtext.ScrolledText(log_frame, height=12, font=("Consolas", 9), bg="#1e1e24", fg="#f8f8f2", insertbackground="white")
        self.txt_log.pack(fill=tk.BOTH, expand=True)
        
        self.write_log("[*] 가상환경 파이썬 패키지 로딩 완료.")
        self.write_log("[*] 옵션을 선택한 후 [뉴스 수집 시작]을 클릭하세요.")

    def _update_settings_badge(self):
        has_key = bool(self.config.get("gemini_api_key"))
        if hasattr(self, 'btn_settings'):
            self.btn_settings.set_status(has_key)

    def _open_settings_popup(self):
        popup = tk.Toplevel(self.root)
        popup.title("환경 설정")
        popup.geometry("560x450")
        popup.resizable(False, False)
        popup.configure(bg=self.bg_color)
        
        popup.transient(self.root)
        popup.grab_set()
        
        notebook = ttk.Notebook(popup)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # --- TAB 1: General ---
        tab_general = ttk.Frame(notebook, style="Card.TFrame", padding=15)
        notebook.add(tab_general, text="일반 설정")
        
        # 1. Output Directory
        ttk.Label(tab_general, text="저장 대상 폴더:").grid(row=0, column=0, sticky=tk.W, pady=10)
        ent_dir = ttk.Entry(tab_general, width=40)
        ent_dir.insert(0, self.config["output_dir"])
        ent_dir.grid(row=0, column=1, sticky=tk.W, padx=10)
        def browse_dir():
            d = filedialog.askdirectory(parent=popup, initialdir="./")
            if d:
                ent_dir.delete(0, tk.END)
                ent_dir.insert(0, d)
        ttk.Button(tab_general, text="폴더 선택", style="Secondary.TButton", command=browse_dir).grid(row=0, column=2)
        
        # 2. Format
        ttk.Label(tab_general, text="개별 저장 포맷:").grid(row=1, column=0, sticky=tk.W, pady=10)
        format_var = tk.StringVar(value=self.config["format"])
        frm_fmt = ttk.Frame(tab_general, style="Card.TFrame")
        frm_fmt.grid(row=1, column=1, columnspan=2, sticky=tk.W, padx=10)
        ttk.Radiobutton(frm_fmt, text=".md", value="md", variable=format_var).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(frm_fmt, text=".txt", value="txt", variable=format_var).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(frm_fmt, text=".docx", value="docx", variable=format_var).pack(side=tk.LEFT)
        
        # 3. HTML Summary
        ttk.Label(tab_general, text="HTML 요약:").grid(row=2, column=0, sticky=tk.W, pady=10)
        summary_var = tk.BooleanVar(value=self.config["summary"])
        ttk.Checkbutton(tab_general, text="수집 후 하나의 HTML 요약 리포트 자동 생성", variable=summary_var).grid(row=2, column=1, columnspan=2, sticky=tk.W, padx=10)
        
        # 4. Scheduler
        ttk.Label(tab_general, text="아침 자동 실행:").grid(row=3, column=0, sticky=tk.W, pady=10)
        
        self.scheduler_active_var = tk.BooleanVar(value=False)
        self._check_existing_scheduler() # Check real status
        
        frm_sched = ttk.Frame(tab_general, style="Card.TFrame")
        frm_sched.grid(row=3, column=1, columnspan=2, sticky=tk.W, padx=10)
        
        chk_sched = ttk.Checkbutton(frm_sched, text="활성화", variable=self.scheduler_active_var)
        chk_sched.pack(side=tk.LEFT, padx=(0, 10))
        
        cb_sched_hour = ttk.Combobox(frm_sched, values=[f"{h:02d}" for h in range(24)], width=3, state="readonly")
        cb_sched_hour.set(self.config["sched_hour"])
        cb_sched_hour.pack(side=tk.LEFT)
        ttk.Label(frm_sched, text="시").pack(side=tk.LEFT, padx=(2, 10))
        
        cb_sched_minute = ttk.Combobox(frm_sched, values=[f"{m:02d}" for m in range(0, 60, 5)], width=3, state="readonly")
        cb_sched_minute.set(self.config["sched_minute"])
        cb_sched_minute.pack(side=tk.LEFT)
        ttk.Label(frm_sched, text="분").pack(side=tk.LEFT, padx=(2, 10))
        
        def apply_sched():
            self.config["sched_hour"] = cb_sched_hour.get()
            self.config["sched_minute"] = cb_sched_minute.get()
            self._save_config()
            self._apply_scheduler_settings(popup)
            
        ttk.Button(frm_sched, text="스케줄 적용", style="Secondary.TButton", command=apply_sched).pack(side=tk.LEFT, padx=10)
        
        def save_general():
            self.config["output_dir"] = ent_dir.get().strip()
            self.config["format"] = format_var.get()
            self.config["summary"] = summary_var.get()
            self.config["sched_hour"] = cb_sched_hour.get()
            self.config["sched_minute"] = cb_sched_minute.get()
            self._save_config()
            messagebox.showinfo("성공", "일반 설정이 저장되었습니다.", parent=popup)

        ttk.Button(tab_general, text="설정 저장", style="Primary.TButton", command=save_general).grid(row=4, column=1, pady=20, sticky=tk.W, padx=10)
        
        # --- TAB 2: API Key ---
        tab_api = ttk.Frame(notebook, style="Card.TFrame", padding=15)
        notebook.add(tab_api, text="API 키 설정")
        
        lbl_api_desc = ttk.Label(tab_api, text="Gemini AI 요약 기능을 사용하기 위한 API Key를 설정합니다.\n키가 없으면 원문 전체를 요약 없이 그대로 수집합니다.")
        lbl_api_desc.pack(anchor=tk.W, pady=(0, 15))
        
        lbl_status = ttk.Label(tab_api, text="", font=("Malgun Gothic", 10, "bold"))
        lbl_status.pack(anchor=tk.W, pady=(0, 10))
        
        frm_api_input = ttk.Frame(tab_api, style="Card.TFrame")
        frm_api_input.pack(fill=tk.X, pady=5)
        
        ttk.Label(frm_api_input, text="API Key:").pack(side=tk.LEFT, padx=(0, 10))
        ent_api_key = ttk.Entry(frm_api_input, width=40, font=("Consolas", 9), show="*")
        ent_api_key.pack(side=tk.LEFT, padx=(0, 10))
        
        def update_api_status():
            has_key = bool(self.config.get("gemini_api_key"))
            if has_key:
                lbl_status.configure(text="✅ 현재 API 키가 저장되어 있습니다.", foreground="#059669")
                ent_api_key.delete(0, tk.END)
                ent_api_key.insert(0, self.config["gemini_api_key"])
            else:
                lbl_status.configure(text="❌ API 키가 등록되지 않았습니다.", foreground="#dc2626")
                ent_api_key.delete(0, tk.END)
            self._update_settings_badge()

        update_api_status()
        
        frm_api_btns = ttk.Frame(tab_api, style="Card.TFrame")
        frm_api_btns.pack(fill=tk.X, pady=15)
        
        def save_api_key():
            key = ent_api_key.get().strip()
            if not key:
                messagebox.showwarning("경고", "API 키를 입력하세요.", parent=popup)
                return
            
            # API 키 검증 (UI 멈춤 방지를 위해 커서 상태 변경)
            popup.config(cursor="wait")
            popup.update()
            try:
                from semnews.ai_utils import validate_api_key
                is_valid, msg = validate_api_key(key)
                if not is_valid:
                    messagebox.showerror("인증 실패", f"유효하지 않은 API 키입니다.\n(API 키가 틀렸거나 권한이 없습니다.)\n\n상세 오류:\n{msg}", parent=popup)
                    return
            finally:
                popup.config(cursor="")
                
            self.config["gemini_api_key"] = key
            self._save_config()
            update_api_status()
            messagebox.showinfo("성공", "API Key가 유효하며 안전하게 저장되었습니다.", parent=popup)
            self.write_log("[*] Gemini API Key가 성공적으로 인증 및 갱신되었습니다.")

        def remove_api_key():
            if messagebox.askyesno("확인", "저장된 API Key를 삭제하시겠습니까?", parent=popup):
                self.config["gemini_api_key"] = ""
                self._save_config()
                update_api_status()
                messagebox.showinfo("성공", "API Key가 삭제되었습니다.", parent=popup)
                self.write_log("[*] Gemini API Key가 제거되었습니다. (요약 기능 비활성화)")

        ttk.Button(frm_api_btns, text="키 저장", style="Primary.TButton", command=save_api_key).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(frm_api_btns, text="키 제거", style="Danger.TButton", command=remove_api_key).pack(side=tk.LEFT)

        # --- TAB 3: Weekly Summary ---
        tab_weekly = ttk.Frame(notebook, style="Card.TFrame", padding=15)
        notebook.add(tab_weekly, text="주간 요약")

        lbl_w_desc = ttk.Label(
            tab_weekly,
            text="기준일로부터 과거 7일간의 수집 기사를 분석하여 주간 리포트를 작성합니다.",
            font=("Malgun Gothic", 9)
        )
        lbl_w_desc.pack(anchor=tk.W, pady=(0, 12))

        # 1. Base Date Selection
        frm_w_date = ttk.Frame(tab_weekly, style="Card.TFrame")
        frm_w_date.pack(fill=tk.X, pady=(0, 12))

        ttk.Label(frm_w_date, text="기준 일자:").pack(side=tk.LEFT, padx=(0, 8))

        today_w = datetime.today()
        cb_w_year = ttk.Combobox(frm_w_date, values=[str(y) for y in range(today_w.year - 2, today_w.year + 2)], width=6, state="readonly")
        cb_w_year.set(str(today_w.year))
        cb_w_year.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(frm_w_date, text="년").pack(side=tk.LEFT, padx=(0, 6))

        cb_w_month = ttk.Combobox(frm_w_date, values=[f"{m:02d}" for m in range(1, 13)], width=4, state="readonly")
        cb_w_month.set(f"{today_w.month:02d}")
        cb_w_month.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(frm_w_date, text="월").pack(side=tk.LEFT, padx=(0, 6))

        cb_w_day = ttk.Combobox(frm_w_date, values=[f"{d:02d}" for d in range(1, 32)], width=4, state="readonly")
        cb_w_day.set(f"{today_w.day:02d}")
        cb_w_day.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(frm_w_date, text="일").pack(side=tk.LEFT, padx=(0, 8))

        # 2. Options
        use_ai_weekly_var = tk.BooleanVar(value=True)
        chk_w_ai = ttk.Checkbutton(tab_weekly, text="AI 심층 트렌드 분석 사용 (해제 시 키워드 자동 분류)", variable=use_ai_weekly_var)
        chk_w_ai.pack(anchor=tk.W, pady=(0, 12))

        # 3. Action Buttons & Status
        frm_w_actions = ttk.Frame(tab_weekly, style="Card.TFrame")
        frm_w_actions.pack(fill=tk.X, pady=(0, 8))

        lbl_w_status = ttk.Label(tab_weekly, text="", font=("Malgun Gothic", 9))
        lbl_w_status.pack(anchor=tk.W, pady=(0, 8))

        def run_weekly_action():
            if self.is_running:
                messagebox.showwarning("진행 중", "현재 다른 작업이 실행 중입니다.", parent=popup)
                return

            w_date_str = f"{cb_w_year.get()}-{cb_w_month.get()}-{cb_w_day.get()}"
            try:
                datetime.strptime(w_date_str, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("오류", "올바르지 않은 날짜 조합입니다.", parent=popup)
                return

            out_dir = self.config.get("output_dir", "./news_docs").strip()
            if not out_dir:
                messagebox.showerror("오류", "저장 폴더 경로를 지정하세요.", parent=popup)
                return

            self.is_running = True
            btn_w_run.configure(state=tk.DISABLED)
            lbl_w_status.configure(text="주간 리포트를 생성하는 중입니다...", foreground="#4f46e5")

            def worker():
                self.write_log(f"[*] 환경 설정에서 주간 뉴스 요약 작업 시작 (기준: {w_date_str})")
                try:
                    saved_md = generate_weekly_summary(
                        base_output_dir=out_dir,
                        end_date_str=w_date_str,
                        use_ai=use_ai_weekly_var.get(),
                        logger=self.write_log
                    )
                    if saved_md and os.path.exists(saved_md):
                        self.latest_weekly_path = saved_md
                        self.root.after(0, lambda: lbl_w_status.configure(text=f"생성 완료: {os.path.basename(saved_md)}", foreground="#059669"))
                        self.root.after(0, lambda: messagebox.showinfo("성공", "주간 리포트 생성이 완료되었습니다!", parent=popup))
                    else:
                        self.root.after(0, lambda: lbl_w_status.configure(text="수집된 기사 데이터가 없습니다.", foreground="#dc2626"))
                        self.root.after(0, lambda: messagebox.showinfo("알림", "해당 기간에 수집된 기사(.md)를 찾지 못했습니다.", parent=popup))
                except Exception as e:
                    err_msg = str(e)
                    self.write_log(f"[!] 주간 요약 에러: {err_msg}")
                    self.root.after(0, lambda m=err_msg: messagebox.showerror("에러", f"작업 중 오류 발생:\n{m}", parent=popup))
                finally:
                    self.is_running = False
                    self.root.after(0, lambda: btn_w_run.configure(state=tk.NORMAL))

            threading.Thread(target=worker, daemon=True).start()

        def open_weekly_action():
            w_date_str = f"{cb_w_year.get()}-{cb_w_month.get()}-{cb_w_day.get()}"
            out_dir = self.config.get("output_dir", "./news_docs").strip()
            target_path = None
            try:
                from datetime import timedelta
                end_dt = datetime.strptime(w_date_str, "%Y-%m-%d")
                start_dt = end_dt - timedelta(days=6)
                filename = f"Weekly_Summary_{start_dt.strftime('%Y%m%d')}_{end_dt.strftime('%Y%m%d')}.md"
                candidate = os.path.join(out_dir, filename)
                if os.path.exists(candidate):
                    target_path = candidate
            except Exception:
                pass

            if not target_path and hasattr(self, 'latest_weekly_path') and self.latest_weekly_path and os.path.exists(self.latest_weekly_path):
                target_path = self.latest_weekly_path

            if target_path and os.path.exists(target_path):
                webbrowser.open(os.path.abspath(target_path))
                self.write_log(f"[*] 주간 리포트 열기: {target_path}")
            else:
                messagebox.showinfo("알림", "선택한 기간의 주간 리포트 파일을 찾을 수 없습니다.\n[주간 요약 생성]을 먼저 진행하세요.", parent=popup)

        btn_w_run = ttk.Button(frm_w_actions, text="주간 요약 생성", style="Primary.TButton", width=16, command=run_weekly_action)
        btn_w_run.pack(side=tk.LEFT, padx=(0, 10))

        btn_w_open = ttk.Button(frm_w_actions, text="주간 요약 확인", style="Secondary.TButton", width=16, command=open_weekly_action)
        btn_w_open.pack(side=tk.LEFT)

        # 4. Weekly Scheduler Management
        ttk.Separator(tab_weekly, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=12)

        lbl_sched_info = ttk.Label(tab_weekly, text="매주 금요일 18:00 주간 리포트 자동 생성 예약", font=("Malgun Gothic", 9, "bold"))
        lbl_sched_info.pack(anchor=tk.W, pady=(0, 6))

        frm_sched_btns = ttk.Frame(tab_weekly, style="Card.TFrame")
        frm_sched_btns.pack(fill=tk.X)

        def register_weekly_sched():
            ws_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
            py_exe = os.path.join(ws_dir, "env", "Scripts", "python.exe")
            if not os.path.exists(py_exe):
                py_exe = sys.executable
            main_py = os.path.join(ws_dir, "SemNews", "src", "semnews", "__main__.py")
            task_name = "SemNewsWeeklySummary"
            cmd = f'schtasks /create /tn "{task_name}" /tr "\\"{py_exe}\\" \\"{main_py}\\" --weekly" /sc weekly /d FRI /st 18:00 /f'
            res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            if res.returncode == 0:
                messagebox.showinfo("성공", "매주 금요일 18:00 자동 실행 스케줄이 등록되었습니다.", parent=popup)
                self.write_log("[*] 주간 리포트 작업 스케줄러 등록 완료 (매주 금요일 18:00)")
            else:
                messagebox.showerror("실패", f"스케줄러 등록 실패:\n{res.stderr or res.stdout}\n관리자 권한으로 실행해 보세요.", parent=popup)

        ttk.Button(frm_sched_btns, text="금요일 자동 예약 등록", style="Secondary.TButton", command=register_weekly_sched).pack(side=tk.LEFT)

        # --- TAB 4: Slack Integration ---
        tab_slack = ttk.Frame(notebook, style="Card.TFrame", padding=15)
        notebook.add(tab_slack, text="슬랙 연동")

        lbl_s_desc = ttk.Label(
            tab_slack,
            text="슬랙 Incoming Webhook을 통해 일간 반도체 뉴스 브리핑을 채널로 전송합니다.",
            font=("Malgun Gothic", 9)
        )
        lbl_s_desc.pack(anchor=tk.W, pady=(0, 10))

        # 1. Webhook URL Input & Status
        lbl_s_status = ttk.Label(tab_slack, text="", font=("Malgun Gothic", 9, "bold"))
        lbl_s_status.pack(anchor=tk.W, pady=(0, 6))

        frm_s_url = ttk.Frame(tab_slack, style="Card.TFrame")
        frm_s_url.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(frm_s_url, text="Webhook URL:").pack(side=tk.LEFT, padx=(0, 8))
        ent_s_url = ttk.Entry(frm_s_url, width=42, font=("Consolas", 8), show="*")
        ent_s_url.pack(side=tk.LEFT, padx=(0, 8))

        def update_slack_status():
            has_url = bool(self.config.get("slack_webhook_url"))
            if has_url:
                lbl_s_status.configure(text="연동 상태: Webhook URL 등록됨", foreground="#059669")
                ent_s_url.delete(0, tk.END)
                ent_s_url.insert(0, self.config["slack_webhook_url"])
            else:
                lbl_s_status.configure(text="연동 상태: Webhook URL 미등록", foreground="#dc2626")
                ent_s_url.delete(0, tk.END)

        update_slack_status()

        frm_s_url_btns = ttk.Frame(tab_slack, style="Card.TFrame")
        frm_s_url_btns.pack(fill=tk.X, pady=(0, 15))

        def save_slack_url():
            url = ent_s_url.get().strip()
            if not url:
                messagebox.showwarning("경고", "Webhook URL을 입력하세요.", parent=popup)
                return
            if not url.startswith("https://hooks.slack.com/"):
                messagebox.showerror("오류", "유효한 슬랙 Webhook URL 형식이 아닙니다.\n(https://hooks.slack.com/services/...)", parent=popup)
                return
            self.config["slack_webhook_url"] = url
            self._save_config()
            update_slack_status()
            messagebox.showinfo("성공", "슬랙 Webhook URL이 안전하게 저장되었습니다.", parent=popup)

        def test_slack_url():
            url = ent_s_url.get().strip()
            if not url:
                messagebox.showwarning("경고", "Webhook URL을 먼저 입력하세요.", parent=popup)
                return
            from semnews.slack import send_slack_webhook
            popup.config(cursor="wait")
            popup.update()
            try:
                ok, msg = send_slack_webhook(url, "[SemNews] 슬랙 연동 테스트 메시지입니다. 연결 성공!")
                if ok:
                    messagebox.showinfo("테스트 성공", "슬랙 채널로 테스트 메시지가 성공적으로 전송되었습니다!", parent=popup)
                else:
                    messagebox.showerror("테스트 실패", f"슬랙 전송에 실패했습니다:\n{msg}", parent=popup)
            finally:
                popup.config(cursor="")

        ttk.Button(frm_s_url_btns, text="URL 저장", style="Primary.TButton", command=save_slack_url).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(frm_s_url_btns, text="테스트 전송", style="Secondary.TButton", command=test_slack_url).pack(side=tk.LEFT)

        # 2. Information and Auto send
        ttk.Separator(tab_slack, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=12)

        lbl_s_info = ttk.Label(
            tab_slack,
            text="* 메인 화면에서 [선택 리포트 열기] 또는 [보고서 확인하기] 클릭 시\n  슬랙으로 송부할지 묻는 팝업을 통해 채널로 즉시 전송할 수 있습니다.",
            font=("Malgun Gothic", 9),
            foreground="#4b5563"
        )
        lbl_s_info.pack(anchor=tk.W, pady=(0, 12))

        slack_auto_var = tk.BooleanVar(value=self.config.get("slack_auto_send", False))
        def toggle_auto_slack():
            self.config["slack_auto_send"] = slack_auto_var.get()
            self._save_config()
        chk_s_auto = ttk.Checkbutton(tab_slack, text="아침 자동 실행(스케줄러) 시 슬랙으로도 자동 전송", variable=slack_auto_var, command=toggle_auto_slack)
        chk_s_auto.pack(anchor=tk.W, pady=(0, 5))

    def write_log(self, message):
        self.root.after(0, self._safe_write_log, message)

    def _safe_write_log(self, message):
        self.txt_log.insert(tk.END, message + "\n")
        self.txt_log.see(tk.END)

    def _open_selected_date_report(self):
        date_str = f"{self.cb_year.get()}-{self.cb_month.get()}-{self.cb_day.get()}"
        output_dir = self.config.get("output_dir", "./news_docs")
        target_dir = os.path.join(output_dir, date_str)
        html_path = os.path.join(target_dir, f"{date_str}_뉴스_요약_리포트.html")
        
        opened = False
        if os.path.exists(html_path):
            webbrowser.open(os.path.abspath(html_path))
            self.write_log(f"[*] {date_str} 리포트 열기 성공: {html_path}")
            opened = True
        elif os.path.exists(target_dir) and any(f.endswith(".md") for f in os.listdir(target_dir)):
            if messagebox.askyesno("리포트 자동 생성", f"{date_str} 날짜의 통합 HTML 리포트가 없습니다.\n해당 날짜에 수집된 기존 기사(md) 데이터를 취합하여 HTML 리포트를 지금 생성하시겠습니까?"):
                self.write_log(f"[*] 기존 데이터를 기반으로 HTML 리포트를 생성합니다: {date_str}")
                from semnews.summarize import compile_md_to_html
                generated_html = compile_md_to_html(target_dir, date_str, html_path)
                if generated_html and os.path.exists(generated_html):
                    webbrowser.open(os.path.abspath(generated_html))
                    self.write_log(f"[+] HTML 리포트 생성 및 열기 성공: {generated_html}")
                    opened = True
                else:
                    messagebox.showerror("오류", "리포트 생성에 실패했습니다. 유효한 파싱 데이터가 없는지 확인하세요.")
        else:
            messagebox.showerror("알림", f"{date_str} 날짜의 요약 리포트 HTML 또는 기존 수집된 기사(md) 데이터를 찾지 못했습니다.\n수집을 먼저 실행했는지 확인해 주세요.")

        # 리포트가 정상적으로 열렸을 때 슬랙 송부 팝업 질문
        if opened:
            self.root.after(150, lambda: self._prompt_slack_send(date_str, output_dir))

    def _prompt_slack_send(self, date_str, output_dir):
        if not messagebox.askyesno("슬랙 전송", f"{date_str} 뉴스 요약을 슬랙 채널로도 송부하시겠습니까?"):
            return

        webhook = self.config.get("slack_webhook_url", "").strip()
        if not webhook:
            messagebox.showwarning(
                "슬랙 미설정",
                "슬랙 Webhook URL이 설정되지 않았습니다.\n우측 상단 [환경 설정] > [슬랙 연동] 탭에서 Webhook URL을 먼저 등록해 주세요."
            )
            return

        def worker():
            self.write_log(f"[*] {date_str} 뉴스 슬랙 전송 시작...")
            from semnews.slack import send_daily_news_to_slack
            try:
                ok, msg = send_daily_news_to_slack(
                    date_str=date_str,
                    base_output_dir=output_dir,
                    webhook_url=webhook,
                    force_scrape=False,
                    use_ai=self.config.get("summary", True),
                    logger=self.write_log
                )
                if ok:
                    self.root.after(0, lambda: messagebox.showinfo("성공", f"슬랙 전송이 완료되었습니다!\n{msg}"))
                else:
                    self.root.after(0, lambda: messagebox.showerror("전송 실패", f"슬랙 전송에 실패했습니다:\n{msg}"))
            except Exception as e:
                err_msg = str(e)
                self.write_log(f"[!] 슬랙 전송 에러: {err_msg}")
                self.root.after(0, lambda m=err_msg: messagebox.showerror("에러", f"작업 중 오류 발생:\n{m}"))

        threading.Thread(target=worker, daemon=True).start()

    def _check_existing_scheduler(self):
        task_name = "SemNewsDailyScraper"
        try:
            res = subprocess.run(f'schtasks /query /tn "{task_name}" /fo list', shell=True, capture_output=True, text=True)
            if res.returncode == 0:
                if hasattr(self, 'scheduler_active_var'):
                    self.scheduler_active_var.set(True)
                time_match = re.search(r'(?:시작 시간|Start Time):\s*(\d{2}):(\d{2})', res.stdout, re.IGNORECASE)
                if time_match:
                    self.config["sched_hour"] = time_match.group(1)
                    self.config["sched_minute"] = time_match.group(2)
            else:
                if hasattr(self, 'scheduler_active_var'):
                    self.scheduler_active_var.set(False)
        except Exception:
            if hasattr(self, 'scheduler_active_var'):
                self.scheduler_active_var.set(False)

    def _apply_scheduler_settings(self, parent_window):
        is_active = self.scheduler_active_var.get()
        task_name = "SemNewsDailyScraper"
        
        if not is_active:
            try:
                cmd_del = f'schtasks /delete /tn "{task_name}" /f'
                subprocess.run(cmd_del, shell=True, capture_output=True, text=True)
                
                bat_path = os.path.abspath(os.path.join("review", "run_scraper.bat"))
                if os.path.exists(bat_path):
                    try:
                        os.remove(bat_path)
                    except Exception:
                        pass
                
                self.write_log("[*] 자동 실행 스케줄(작업 스케줄러)이 제거되었습니다.")
                messagebox.showinfo("스케줄러", "자동 실행 스케줄이 취소 및 제거되었습니다.", parent=parent_window)
            except Exception as e:
                messagebox.showerror("오류", f"스케줄 해제 중 에러 발생:\n{str(e)}", parent=parent_window)
            return
            
        st_time = f"{self.config['sched_hour']}:{self.config['sched_minute']}"
        
        try:
            workspace_path = os.path.abspath(".")
            os.makedirs("review", exist_ok=True)
            bat_path = os.path.abspath(os.path.join("review", "run_scraper.bat"))
            
            is_frozen = getattr(sys, 'frozen', False)
            if is_frozen:
                exe_path = sys.executable
                bat_content = f'@echo off\ncd /d "{workspace_path}"\nstart "" "{exe_path}" --open\n'
            else:
                pythonw_path = os.path.abspath(os.path.join("env", "Scripts", "pythonw.exe"))
                if not os.path.exists(pythonw_path):
                    pythonw_path = sys.executable.replace("python.exe", "pythonw.exe")
                main_py_path = os.path.abspath(os.path.join("SemNews", "src", "semnews", "__main__.py"))
                bat_content = f'@echo off\ncd /d "{workspace_path}"\nstart "" "{pythonw_path}" "{main_py_path}" --open\n'
                
            with open(bat_path, "w", encoding="mbcs") as f:
                f.write(bat_content)
                
            cmd_create = f'schtasks /create /tn "{task_name}" /tr "\"{bat_path}\"" /sc daily /st {st_time} /f'
            res = subprocess.run(cmd_create, shell=True, capture_output=True, text=True)
            
            if res.returncode == 0:
                self.write_log(f"[*] 아침 자동 실행 스케줄 등록 완료: 매일 {st_time}")
                messagebox.showinfo("스케줄러", f"매일 {st_time}에 백그라운드로 실행되도록 등록되었습니다.", parent=parent_window)
            else:
                err = res.stderr.strip()
                self.write_log(f"[!] 스케줄 등록 실패: {err}")
                messagebox.showerror("오류", f"윈도우 작업 스케줄러 등록 실패:\n{err}", parent=parent_window)
                
        except Exception as e:
            messagebox.showerror("오류", f"스케줄 작업 구성 중 예외 발생:\n{str(e)}", parent=parent_window)

    def _start_crawling_thread(self):
        if self.is_running:
            return
            
        date_str = f"{self.cb_year.get()}-{self.cb_month.get()}-{self.cb_day.get()}"
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("오류", "올바르지 않은 날짜 조합입니다.")
            return
            
        output_dir = self.config.get("output_dir", "").strip()
        if not output_dir:
            messagebox.showerror("오류", "저장 폴더 경로를 지정하세요. (설정에서 확인)")
            return
            
        self.is_running = True
        self.btn_run.configure(state=tk.DISABLED)
        self.btn_open.configure(state=tk.DISABLED)
        self.saved_html_path = None
        self.txt_log.delete(1.0, tk.END)
        
        threading.Thread(target=self._crawling_worker, args=(date_str, output_dir), daemon=True).start()

    def _crawling_worker(self, date_str, output_dir):
        file_format = self.config.get("format", "md")
        no_summary = not self.config.get("summary", True)
        
        self.write_log(f"[*] 뉴스 수집 작업 시작 (대상 날짜: {date_str})")
        self.write_log("-" * 60)
        
        try:
            saved_html = run_workflow(
                date_str=date_str,
                base_output_dir=output_dir,
                file_format=file_format,
                no_summary=no_summary,
                summarize_only=False,
                use_ai=self.use_ai_var.get(),
                logger=self.write_log
            )
            
            self.write_log("-" * 60)
            self.write_log("[*] 모든 작업이 완료되었습니다.")
            
            if saved_html and os.path.exists(saved_html):
                self.saved_html_path = saved_html
                self.root.after(0, self._enable_open_button)
                self.root.after(0, lambda: messagebox.showinfo("성공", "뉴스 수집 및 요약 리포트 작성이 완료되었습니다!"))
            else:
                self.root.after(0, lambda: messagebox.showinfo("완료", "뉴스 기사 수집 작업이 완료되었습니다."))
                
            # 슬랙 자동 전송 연동 (설정 활성화 시)
            if self.config.get("slack_auto_send") and self.config.get("slack_webhook_url"):
                self.write_log("[*] 슬랙 자동 전송 설정에 따라 채널로 뉴스를 발송합니다...")
                from semnews.slack import send_daily_news_to_slack
                s_ok, s_msg = send_daily_news_to_slack(
                    date_str=date_str,
                    base_output_dir=output_dir,
                    webhook_url=self.config["slack_webhook_url"],
                    force_scrape=False,
                    use_ai=self.use_ai_var.get(),
                    logger=self.write_log
                )
                if s_ok:
                    self.write_log(f"[+] 슬랙 자동 발송 성공: {s_msg}")
                else:
                    self.write_log(f"[!] 슬랙 자동 발송 실패: {s_msg}")
                
        except Exception as e:
            err_msg = str(e)
            self.write_log(f"[!] 심각한 시스템 에러 발생: {err_msg}")
            self.root.after(0, lambda m=err_msg: messagebox.showerror("에러", f"작업 중 오류가 발생했습니다:\n{m}"))
            
        finally:
            self.is_running = False
            self.root.after(0, self._enable_run_button)

    def _enable_run_button(self):
        self.btn_run.configure(state=tk.NORMAL)

    def _enable_open_button(self):
        self.btn_open.configure(state=tk.NORMAL)

    def _open_html_report(self):
        if self.saved_html_path and os.path.exists(self.saved_html_path):
            webbrowser.open(os.path.abspath(self.saved_html_path))
            date_str = f"{self.cb_year.get()}-{self.cb_month.get()}-{self.cb_day.get()}"
            output_dir = self.config.get("output_dir", "./news_docs")
            self.root.after(150, lambda: self._prompt_slack_send(date_str, output_dir))
        else:
            messagebox.showerror("오류", "리포트 파일 경로를 찾을 수 없습니다.")

def start_gui():
    root = tk.Tk()
    app = SemNewsGUI(root)
    root.mainloop()

if __name__ == "__main__":
    start_gui()


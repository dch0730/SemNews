import os
import sys
import threading
import webbrowser
import subprocess
import re
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from semnews.cli import run_workflow

class SemNewsGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("SemNews - KSIA 반도체 뉴스 수집기")
        self.root.geometry("700x720")
        self.root.resizable(False, False)
        
        # Set window icon if exists
        icon_path = os.path.abspath(os.path.join("review", "icon.ico"))
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception:
                pass
                
        # Set theme colors
        self.bg_color = "#f3f4f6"
        self.card_bg = "#ffffff"
        self.primary_color = "#4f46e5"
        self.text_color = "#1f2937"
        
        self.root.configure(bg=self.bg_color)
        self.saved_html_path = None
        self.is_running = False
        
        self._setup_styles()
        self._create_widgets()
        self._set_default_values()
        self._check_existing_scheduler()

    def _setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Configure frames and elements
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

        self.style.configure("TRadiobutton", background=self.card_bg, foreground=self.text_color, font=("Malgun Gothic", 10))
        self.style.configure("TCheckbutton", background=self.card_bg, foreground=self.text_color, font=("Malgun Gothic", 10))

    def _create_widgets(self):
        # Header Area
        header_frame = ttk.Frame(self.root, padding="20 15 20 5")
        header_frame.pack(fill=tk.X)
        
        lbl_title = ttk.Label(header_frame, text="KSIA 데일리 반도체 뉴스 수집 대시보드", style="Header.TLabel")
        lbl_title.pack(anchor=tk.W)
        lbl_subtitle = ttk.Label(header_frame, text="수집할 날짜와 조건을 설정하고 뉴스 크롤링을 시작하세요.", style="Sub.TLabel")
        lbl_subtitle.pack(anchor=tk.W, pady=(2, 0))
        
        # Main Settings Card (Frame)
        main_card = ttk.Frame(self.root, padding=20, style="Card.TFrame")
        main_card.pack(fill=tk.X, padx=20, pady=10)
        
        # 1. Date Selection Row
        lbl_date = ttk.Label(main_card, text="수집 대상 날짜 :")
        lbl_date.grid(row=0, column=0, sticky=tk.W, pady=8)
        
        date_select_frame = ttk.Frame(main_card, style="Card.TFrame")
        date_select_frame.grid(row=0, column=1, columnspan=2, sticky=tk.W, pady=8)
        
        # Years combobox
        current_year = datetime.today().year
        self.cb_year = ttk.Combobox(date_select_frame, values=[str(y) for y in range(current_year - 2, current_year + 1)], width=6, state="readonly")
        self.cb_year.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(date_select_frame, text="년").pack(side=tk.LEFT, padx=(0, 6))
        
        # Months combobox
        self.cb_month = ttk.Combobox(date_select_frame, values=[f"{m:02d}" for m in range(1, 13)], width=4, state="readonly")
        self.cb_month.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(date_select_frame, text="월").pack(side=tk.LEFT, padx=(0, 6))
        
        # Days combobox
        self.cb_day = ttk.Combobox(date_select_frame, values=[f"{d:02d}" for d in range(1, 32)], width=4, state="readonly")
        self.cb_day.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Label(date_select_frame, text="일").pack(side=tk.LEFT, padx=(0, 15))
        
        # Past report open button next to the day combos
        btn_open_past = ttk.Button(date_select_frame, text="선택 리포트 열기 📂", style="Secondary.TButton", width=16, command=self._open_selected_date_report)
        btn_open_past.pack(side=tk.LEFT)
        
        # 2. Output Directory Row
        lbl_dir = ttk.Label(main_card, text="저장 대상 폴더 :")
        lbl_dir.grid(row=1, column=0, sticky=tk.W, pady=8)
        
        self.ent_dir = ttk.Entry(main_card, width=42, font=("Malgun Gothic", 9))
        self.ent_dir.grid(row=1, column=1, sticky=tk.W, pady=8, padx=(0, 10))
        
        btn_browse = ttk.Button(main_card, text="폴더 선택", style="Secondary.TButton", command=self._browse_directory)
        btn_browse.grid(row=1, column=2, sticky=tk.W, pady=8)
        
        # 3. Format Selection Row
        lbl_format = ttk.Label(main_card, text="개별 저장 포맷 :")
        lbl_format.grid(row=2, column=0, sticky=tk.W, pady=8)
        
        self.format_var = tk.StringVar(value="md")
        format_frame = ttk.Frame(main_card, style="Card.TFrame")
        format_frame.grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=8)
        
        ttk.Radiobutton(format_frame, text="Markdown (.md)", value="md", variable=self.format_var, command=self._toggle_summary_checkbox).pack(side=tk.LEFT, padx=(0, 15))
        ttk.Radiobutton(format_frame, text="Plain Text (.txt)", value="txt", variable=self.format_var, command=self._toggle_summary_checkbox).pack(side=tk.LEFT, padx=(0, 15))
        ttk.Radiobutton(format_frame, text="Word Document (.docx)", value="docx", variable=self.format_var, command=self._toggle_summary_checkbox).pack(side=tk.LEFT)
        
        # 4. Generate HTML Option Row
        lbl_summary = ttk.Label(main_card, text="HTML 요약 보고서 :")
        lbl_summary.grid(row=3, column=0, sticky=tk.W, pady=8)
        
        self.summary_var = tk.BooleanVar(value=True)
        self.chk_summary = ttk.Checkbutton(main_card, text="수집 후 하나의 HTML 요약 리포트 자동 생성", variable=self.summary_var)
        self.chk_summary.grid(row=3, column=1, columnspan=2, sticky=tk.W, pady=8)
        
        # Scheduler Settings Card (Frame)
        sched_card = ttk.Frame(self.root, padding="20 12 20 12", style="Card.TFrame")
        sched_card.pack(fill=tk.X, padx=20, pady=5)
        
        lbl_sched_title = ttk.Label(sched_card, text="아침 자동 실행 스케줄러 설정 (윈도우 작업 스케줄러 연동)", font=("Malgun Gothic", 9, "bold"))
        lbl_sched_title.grid(row=0, column=0, columnspan=3, sticky=tk.W, pady=(0, 5))
        
        self.scheduler_active_var = tk.BooleanVar(value=False)
        self.chk_sched = ttk.Checkbutton(sched_card, text="매일 아침 자동 실행 활성화", variable=self.scheduler_active_var, command=self._toggle_scheduler_widgets)
        self.chk_sched.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        sched_time_frame = ttk.Frame(sched_card, style="Card.TFrame")
        sched_time_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=10)
        
        self.cb_sched_hour = ttk.Combobox(sched_time_frame, values=[f"{h:02d}" for h in range(24)], width=3, state="readonly")
        self.cb_sched_hour.pack(side=tk.LEFT, padx=(0, 2))
        ttk.Label(sched_time_frame, text="시").pack(side=tk.LEFT, padx=(0, 5))
        
        self.cb_sched_minute = ttk.Combobox(sched_time_frame, values=[f"{m:02d}" for m in range(0, 60, 5)], width=3, state="readonly")
        self.cb_sched_minute.pack(side=tk.LEFT, padx=(0, 2))
        ttk.Label(sched_time_frame, text="분").pack(side=tk.LEFT)
        
        self.btn_sched_save = ttk.Button(sched_card, text="스케줄 저장/취소 💾", style="Secondary.TButton", width=16, command=self._apply_scheduler_settings)
        self.btn_sched_save.grid(row=1, column=2, sticky=tk.W, pady=5, padx=(10, 0))
        
        # 5. Buttons Row (Action panel)
        btn_frame = ttk.Frame(self.root, padding="20 5 20 5")
        btn_frame.pack(fill=tk.X)
        
        self.btn_run = ttk.Button(btn_frame, text="뉴스 수집 시작 🚀", style="Primary.TButton", width=18, command=self._start_crawling_thread)
        self.btn_run.pack(side=tk.LEFT, padx=(0, 10))
        
        self.btn_open = ttk.Button(btn_frame, text="보고서 확인하기 ↗", style="Secondary.TButton", width=18, command=self._open_html_report)
        self.btn_open.pack(side=tk.LEFT)
        self.btn_open.configure(state=tk.DISABLED)
        
        # Console Log Panel
        log_frame = ttk.Frame(self.root, padding="20 10 20 20")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        lbl_log = ttk.Label(log_frame, text="수집 진행 로그", background=self.bg_color, font=("Malgun Gothic", 9, "bold"))
        lbl_log.pack(anchor=tk.W, pady=(0, 5))
        
        self.txt_log = scrolledtext.ScrolledText(log_frame, height=9, font=("Consolas", 9), bg="#1e1e24", fg="#f8f8f2", insertbackground="white")
        self.txt_log.pack(fill=tk.BOTH, expand=True)
        
        # Initial Log Messages
        self.write_log("[*] 가상환경 파이썬 패키지 로딩 완료.")
        self.write_log("[*] 옵션을 선택한 후 [뉴스 수집 시작]을 클릭하세요.")

    def _set_default_values(self):
        today = datetime.today()
        self.cb_year.set(str(today.year))
        self.cb_month.set(f"{today.month:02d}")
        self.cb_day.set(f"{today.day:02d}")
        self.ent_dir.insert(0, "./news_docs")
        
        self.cb_sched_hour.set("08")
        self.cb_sched_minute.set("30")

    def _browse_directory(self):
        selected_dir = filedialog.askdirectory(initialdir="./")
        if selected_dir:
            self.ent_dir.delete(0, tk.END)
            self.ent_dir.insert(0, selected_dir)

    def _toggle_summary_checkbox(self):
        if self.format_var.get() == "md":
            self.chk_summary.configure(state=tk.NORMAL)
        else:
            self.chk_summary.configure(state=tk.DISABLED)
            self.summary_var.set(False)

    def _toggle_scheduler_widgets(self):
        if self.scheduler_active_var.get():
            self.cb_sched_hour.configure(state="readonly")
            self.cb_sched_minute.configure(state="readonly")
        else:
            self.cb_sched_hour.configure(state="disabled")
            self.cb_sched_minute.configure(state="disabled")

    def write_log(self, message):
        self.root.after(0, self._safe_write_log, message)

    def _safe_write_log(self, message):
        self.txt_log.insert(tk.END, message + "\n")
        self.txt_log.see(tk.END)

    def _open_selected_date_report(self):
        date_str = f"{self.cb_year.get()}-{self.cb_month.get()}-{self.cb_day.get()}"
        output_dir = self.ent_dir.get().strip()
        html_path = os.path.join(output_dir, date_str, f"{date_str}_뉴스_요약_리포트.html")
        
        if os.path.exists(html_path):
            webbrowser.open(os.path.abspath(html_path))
            self.write_log(f"[*] {date_str} 리포트 열기 성공: {html_path}")
        else:
            messagebox.showerror("알림", f"{date_str} 날짜의 요약 리포트 HTML 파일을 찾지 못했습니다.\n수집을 먼저 실행했는지 확인해 주세요.")

    def _check_existing_scheduler(self):
        task_name = "SemNewsDailyScraper"
        try:
            res = subprocess.run(f'schtasks /query /tn "{task_name}" /fo list', shell=True, capture_output=True, text=True)
            if res.returncode == 0:
                self.scheduler_active_var.set(True)
                time_match = re.search(r'(?:시작 시간|Start Time):\s*(\d{2}):(\d{2})', res.stdout, re.IGNORECASE)
                if time_match:
                    self.cb_sched_hour.set(time_match.group(1))
                    self.cb_sched_minute.set(time_match.group(2))
                    self.write_log(f"[*] 기존 자동 실행 작업 감지: 매일 {time_match.group(1)}시 {time_match.group(2)}분")
                else:
                    self.cb_sched_hour.set("08")
                    self.cb_sched_minute.set("30")
                self._toggle_scheduler_widgets()
            else:
                self.scheduler_active_var.set(False)
                self._toggle_scheduler_widgets()
        except Exception:
            self.scheduler_active_var.set(False)
            self._toggle_scheduler_widgets()

    def _apply_scheduler_settings(self):
        is_active = self.scheduler_active_var.get()
        task_name = "SemNewsDailyScraper"
        
        if not is_active:
            try:
                cmd_del = f'schtasks /delete /tn "{task_name}" /f'
                res = subprocess.run(cmd_del, shell=True, capture_output=True, text=True)
                
                bat_path = os.path.abspath(os.path.join("review", "run_scraper.bat"))
                if os.path.exists(bat_path):
                    try:
                        os.remove(bat_path)
                    except Exception:
                        pass
                
                self.write_log("[*] 자동 실행 스케줄(작업 스케줄러)이 제거되었습니다.")
                messagebox.showinfo("스케줄러", "자동 실행 스케줄이 취소 및 제거되었습니다.")
                self._toggle_scheduler_widgets()
            except Exception as e:
                messagebox.showerror("오류", f"스케줄 해제 중 에러 발생:\n{str(e)}")
            return
            
        st_time = f"{self.cb_sched_hour.get()}:{self.cb_sched_minute.get()}"
        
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
                
            # Windows CMD에서 한글 경로를 정상적으로 읽기 위해 ANSI(mbcs) 인코딩 사용
            with open(bat_path, "w", encoding="mbcs") as f:
                f.write(bat_content)
                
            cmd_create = f'schtasks /create /tn "{task_name}" /tr "\"{bat_path}\"" /sc daily /st {st_time} /f'
            res = subprocess.run(cmd_create, shell=True, capture_output=True, text=True)
            
            if res.returncode == 0:
                self.write_log(f"[*] 아침 자동 실행 스케줄 등록 완료: 매일 {st_time}")
                messagebox.showinfo("스케줄러", f"매일 {st_time}에 백그라운드로 실행되어 기사를 자동 팝업하도록 등록되었습니다.")
                self._toggle_scheduler_widgets()
            else:
                err = res.stderr.strip()
                self.write_log(f"[!] 스케줄 등록 실패: {err}")
                messagebox.showerror("오류", f"윈도우 작업 스케줄러 등록 실패:\n{err}")
                
        except Exception as e:
            messagebox.showerror("오류", f"스케줄 작업 구성 중 예외 발생:\n{str(e)}")

    def _start_crawling_thread(self):
        if self.is_running:
            return
            
        date_str = f"{self.cb_year.get()}-{self.cb_month.get()}-{self.cb_day.get()}"
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("오류", "올바르지 않은 날짜 조합입니다.")
            return
            
        output_dir = self.ent_dir.get().strip()
        if not output_dir:
            messagebox.showerror("오류", "저장 폴더 경로를 지정하세요.")
            return
            
        self.is_running = True
        self.btn_run.configure(state=tk.DISABLED)
        self.btn_open.configure(state=tk.DISABLED)
        self.saved_html_path = None
        self.txt_log.delete(1.0, tk.END)
        
        threading.Thread(target=self._crawling_worker, args=(date_str, output_dir), daemon=True).start()

    def _crawling_worker(self, date_str, output_dir):
        file_format = self.format_var.get()
        no_summary = not self.summary_var.get()
        
        self.write_log(f"[*] 뉴스 수집 작업 시작 (대상 날짜: {date_str})")
        self.write_log("-" * 60)
        
        try:
            saved_html = run_workflow(
                date_str=date_str,
                base_output_dir=output_dir,
                file_format=file_format,
                no_summary=no_summary,
                summarize_only=False,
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
                
        except Exception as e:
            self.write_log(f"[!] 심각한 시스템 에러 발생: {str(e)}")
            self.root.after(0, lambda: messagebox.showerror("에러", f"작업 중 오류가 발생했습니다:\n{str(e)}"))
            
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
        else:
            messagebox.showerror("오류", "리포트 파일 경로를 찾을 수 없습니다.")

def start_gui():
    root = tk.Tk()
    app = SemNewsGUI(root)
    root.mainloop()

if __name__ == "__main__":
    start_gui()

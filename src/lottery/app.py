from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .core import LotteryError, LotteryPool, normalize_participants


DEFAULT_PARTICIPANTS = "张三\n李四\n王五\n赵六"


def parse_draw_count(raw_value: str) -> int:
    value = raw_value.strip()
    if not value:
        raise LotteryError("请输入有效人数")

    try:
        count = int(value)
    except ValueError as exc:
        raise LotteryError("请输入有效人数") from exc

    if count <= 0:
        raise LotteryError("人数必须大于 0")

    return count


class LotteryApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("抽奖")
        self.geometry("880x560")
        self.minsize(720, 480)

        self._pool: LotteryPool | None = None
        self._participants_version = ""

        self._configure_style()
        self._build_layout()
        self._set_default_content()

    def _configure_style(self) -> None:
        self.configure(bg="#f7f7f8")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#f7f7f8")
        style.configure("Panel.TFrame", background="#ffffff", relief="flat")
        style.configure("TLabel", background="#f7f7f8", foreground="#171717")
        style.configure("Panel.TLabel", background="#ffffff", foreground="#171717")
        style.configure("Muted.TLabel", background="#ffffff", foreground="#737373")
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 18, "bold"))
        style.configure("Section.TLabel", font=("Microsoft YaHei UI", 11, "bold"))
        style.configure("TButton", padding=(14, 8), font=("Microsoft YaHei UI", 10))
        style.configure("Primary.TButton", padding=(18, 10), font=("Microsoft YaHei UI", 11, "bold"))
        style.configure("TSpinbox", padding=(8, 6))

    def _build_layout(self) -> None:
        container = ttk.Frame(self, padding=24)
        container.pack(fill=tk.BOTH, expand=True)
        container.columnconfigure(0, weight=3)
        container.columnconfigure(1, weight=2)
        container.rowconfigure(1, weight=1)

        header = ttk.Frame(container)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        header.columnconfigure(0, weight=1)

        ttk.Label(header, text="抽奖", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(header, text="导入名单", command=self._import_participants).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(header, text="清空", command=self._clear_all).grid(row=0, column=2)

        left_panel = ttk.Frame(container, style="Panel.TFrame", padding=16)
        left_panel.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        left_panel.rowconfigure(1, weight=1)
        left_panel.columnconfigure(0, weight=1)

        ttk.Label(left_panel, text="名单", style="Section.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.participants_text = tk.Text(
            left_panel,
            borderwidth=0,
            padx=12,
            pady=12,
            font=("Microsoft YaHei UI", 11),
            foreground="#171717",
            background="#fafafa",
            insertbackground="#171717",
            wrap=tk.WORD,
            undo=True,
        )
        self.participants_text.grid(row=1, column=0, sticky="nsew")

        right_panel = ttk.Frame(container, style="Panel.TFrame", padding=16)
        right_panel.grid(row=1, column=1, sticky="nsew")
        right_panel.columnconfigure(0, weight=1)
        right_panel.rowconfigure(5, weight=1)

        ttk.Label(right_panel, text="设置", style="Section.TLabel").grid(row=0, column=0, sticky="w")

        controls = ttk.Frame(right_panel, style="Panel.TFrame")
        controls.grid(row=1, column=0, sticky="ew", pady=(12, 16))
        controls.columnconfigure(1, weight=1)

        ttk.Label(controls, text="人数", style="Panel.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.draw_count = tk.StringVar(value="1")
        self.draw_count_input = ttk.Spinbox(controls, from_=1, to=999, textvariable=self.draw_count, width=8)
        self.draw_count_input.grid(row=0, column=1, sticky="w")

        action_bar = ttk.Frame(right_panel, style="Panel.TFrame")
        action_bar.grid(row=2, column=0, sticky="ew")
        action_bar.columnconfigure(0, weight=1)
        action_bar.columnconfigure(1, weight=1)

        ttk.Button(action_bar, text="开始抽奖", style="Primary.TButton", command=self._draw).grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        ttk.Button(action_bar, text="重置", command=self._reset_pool).grid(row=0, column=1, sticky="ew")

        self.stats_label = ttk.Label(right_panel, text="共 0 人 · 剩余 0 人", style="Muted.TLabel")
        self.stats_label.grid(row=3, column=0, sticky="w", pady=(16, 16))

        ttk.Label(right_panel, text="结果", style="Section.TLabel").grid(row=4, column=0, sticky="w", pady=(0, 8))
        self.result_list = tk.Listbox(
            right_panel,
            borderwidth=0,
            activestyle="none",
            font=("Microsoft YaHei UI", 13),
            foreground="#171717",
            background="#fafafa",
            selectbackground="#e5e7eb",
            highlightthickness=0,
        )
        self.result_list.grid(row=5, column=0, sticky="nsew")

    def _set_default_content(self) -> None:
        self.participants_text.insert("1.0", DEFAULT_PARTICIPANTS)
        self._refresh_pool()

    def _get_participant_lines(self) -> list[str]:
        content = self.participants_text.get("1.0", tk.END)
        return content.splitlines()

    def _refresh_pool(self) -> None:
        participants = normalize_participants(self._get_participant_lines())
        current_version = "\n".join(participants)

        if self._pool is None or current_version != self._participants_version:
            self._pool = LotteryPool(participants)
            self._participants_version = current_version
            self.result_list.delete(0, tk.END)

        self._update_stats()

    def _draw(self) -> None:
        try:
            self._refresh_pool()
            if self._pool is None:
                raise LotteryError("At least one participant is required")

            winners = self._pool.draw(parse_draw_count(self.draw_count.get()))
        except LotteryError as exc:
            messagebox.showerror("无法抽奖", str(exc))
            return

        for winner in winners:
            self.result_list.insert(tk.END, winner)
        self._update_stats()

    def _reset_pool(self) -> None:
        try:
            self._participants_version = ""
            self._refresh_pool()
        except LotteryError as exc:
            messagebox.showerror("无法重置", str(exc))

    def _clear_all(self) -> None:
        self.participants_text.delete("1.0", tk.END)
        self.result_list.delete(0, tk.END)
        self._pool = None
        self._participants_version = ""
        self._update_stats()

    def _import_participants(self) -> None:
        file_path = filedialog.askopenfilename(
            title="导入名单",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not file_path:
            return

        try:
            content = Path(file_path).read_text(encoding="utf-8-sig")
            normalize_participants(content.splitlines())
        except (OSError, UnicodeDecodeError, LotteryError) as exc:
            messagebox.showerror("导入失败", str(exc))
            return

        self.participants_text.delete("1.0", tk.END)
        self.participants_text.insert("1.0", content)
        self._reset_pool()

    def _update_stats(self) -> None:
        if self._pool is None:
            self.stats_label.configure(text="共 0 人 · 剩余 0 人")
            self.draw_count_input.configure(to=1)
            return

        self.draw_count_input.configure(to=max(1, self._pool.remaining_count))
        self.stats_label.configure(text=f"共 {self._pool.total_count} 人 · 剩余 {self._pool.remaining_count} 人")


def run() -> None:
    app = LotteryApp()
    app.mainloop()


import tkinter as tk
from tkinter.scrolledtext import ScrolledText
from typing import Callable

from gui.styles import AppleStyles, get_system_font
from utils.text_cleanup import clean_lines


class CleanupDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk, styles: AppleStyles, source: str, copy: Callable[[str], bool]):
        super().__init__(parent)
        self.title("清理文本")
        self.transient(parent)
        self.source = source
        self.copy = copy
        self.colors = styles.colors
        colors = styles.colors
        font = (get_system_font(), max(9, int(12 * styles.font_scale)))
        self.configure(bg=colors.bg_card, padx=16, pady=16)
        self.bind("<Escape>", lambda event: self.destroy())
        self.bind("<MouseWheel>", lambda event: "break")

        tk.Label(self, text="清理预览 · 原记录保持不变", font=font, bg=colors.bg_card,
                 fg=colors.text_secondary).pack(anchor="w")
        self.options = {}
        for key, label, default in [
            ("trim", "去掉每行首尾空白", False),
            ("remove_blank", "删除空白行", True),
            ("deduplicate", "重复行只保留第一行", False),
        ]:
            var = tk.BooleanVar(self, value=default)
            self.options[key] = var
            tk.Checkbutton(self, text=label, variable=var, command=self.refresh, font=font,
                           bg=colors.bg_card, fg=colors.text_primary, selectcolor=colors.bg_secondary,
                           activebackground=colors.hover, activeforeground=colors.text_primary).pack(anchor="w")

        actions = tk.Frame(self, bg=colors.bg_card)
        actions.pack(side="bottom", fill="x")
        self.confirm = tk.Button(actions, text="复制结果", command=self.submit, font=font,
                                 disabledforeground=colors.text_secondary, **styles.get_button_style())
        self.confirm.pack(side="right")
        tk.Button(actions, text="取消", command=self.destroy, font=font,
                  **styles.get_button_style(False)).pack(side="right", padx=8)
        self.status = tk.Label(self, bg=colors.bg_card, fg=colors.text_secondary, font=font)
        self.status.pack(side="bottom", anchor="w", pady=(0, 10))
        self.preview = ScrolledText(self, width=46, height=10, wrap="char", font=font, exportselection=False,
                                    bg=colors.bg_secondary, fg=colors.text_primary, relief="flat", padx=8, pady=8)
        self.preview.pack(fill="both", expand=True, pady=10)
        self.refresh()
        self.update_idletasks()
        min_height = self.winfo_reqheight() - self.preview.winfo_reqheight() + 88
        self.minsize(max(340, actions.winfo_reqwidth() + 40), min_height)
        self.grab_set()
        self.confirm.focus_set()

    def refresh(self):
        self.result = clean_lines(self.source, **{key: var.get() for key, var in self.options.items()})
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", self.result.replace("\r\n", "\n").replace("\r", "\n"))
        self.preview.configure(state="disabled")
        if not self.result.strip():
            message = "结果为空，请调整选项"
        elif self.result == self.source:
            message = "内容未变化"
        else:
            message = f"原文 {len(self.source)} 字符 → 结果 {len(self.result)} 字符"
        self.status.configure(text=message)
        enabled = bool(self.result.strip())
        self.confirm.configure(state="normal" if enabled else "disabled",
                               bg=self.colors.accent if enabled else self.colors.bg_secondary,
                               cursor="hand2" if enabled else "arrow")

    def submit(self):
        if self.copy(self.result):
            self.destroy()
        else:
            self.status.configure(text="复制失败，请重试")

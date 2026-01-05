import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
from Source.Logic.Syncer import DirSyncer, SyncResult

class DirSyncApp:
    """目录同步 GUI"""

    def __init__(self, Root: tk.Tk):
        self.Root = Root
        self.Root.title("目录对比同步工具")
        self.Root.geometry("900x600")
        self.Root.resizable(True, True)

        self.SrcPath = tk.StringVar()
        self.DstPath = tk.StringVar()
        self.Progress = tk.DoubleVar(value=0)
        self.ProgressCount = tk.StringVar(value="0/0")
        self.ProgressPct = tk.StringVar(value="0%")
        self.IsSyncing = False

        self._SetupUI()

    def _SetupUI(self):
        # 主容器使用 grid 布局
        MainFrame = ttk.Frame(self.Root, padding="10")
        MainFrame.pack(fill=tk.BOTH, expand=True)
        MainFrame.columnconfigure(0, weight=1)
        MainFrame.columnconfigure(1, weight=0)
        MainFrame.rowconfigure(2, weight=1)

        # 源目录
        SrcFrame = ttk.LabelFrame(MainFrame, text="源目录", padding="5")
        SrcFrame.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        ttk.Entry(SrcFrame, textvariable=self.SrcPath).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ttk.Button(SrcFrame, text="浏览...", command=self._SelectSrc).pack(side=tk.RIGHT)

        # 目标目录
        DstFrame = ttk.LabelFrame(MainFrame, text="目标目录", padding="5")
        DstFrame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ttk.Entry(DstFrame, textvariable=self.DstPath).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ttk.Button(DstFrame, text="浏览...", command=self._SelectDst).pack(side=tk.RIGHT)

        # 同步按钮（跨两行）
        Style = ttk.Style()
        Style.configure("Big.TButton", font=("", 12, "bold"), padding=10)
        self.SyncBtn = ttk.Button(MainFrame, text="开始同步", command=self._StartSync, style="Big.TButton")
        self.SyncBtn.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(10, 0), pady=(0, 10))

        # 进度条
        self.ProgressBar = ttk.Progressbar(MainFrame, variable=self.Progress, maximum=100)
        self.ProgressBar.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        # 进度信息
        InfoFrame = ttk.Frame(MainFrame)
        InfoFrame.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=(0, 10))
        ttk.Label(InfoFrame, textvariable=self.ProgressCount).pack(side=tk.LEFT)
        ttk.Label(InfoFrame, textvariable=self.ProgressPct).pack(side=tk.RIGHT)

        # 日志
        MainFrame.rowconfigure(3, weight=1)
        LogFrame = ttk.LabelFrame(MainFrame, text="同步日志", padding="5")
        LogFrame.grid(row=3, column=0, columnspan=2, sticky="nsew")
        Scrollbar = ttk.Scrollbar(LogFrame)
        Scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.LogText = tk.Text(LogFrame, height=10, yscrollcommand=Scrollbar.set, state=tk.DISABLED)
        self.LogText.pack(fill=tk.BOTH, expand=True)
        Scrollbar.config(command=self.LogText.yview)

        # 日志颜色
        self.LogText.tag_configure("added", foreground="green")
        self.LogText.tag_configure("modified", foreground="blue")
        self.LogText.tag_configure("deleted", foreground="red")
        self.LogText.tag_configure("info", foreground="black")

    def _SelectSrc(self):
        Path = filedialog.askdirectory(title="选择源目录")
        if Path:
            self.SrcPath.set(Path)

    def _SelectDst(self):
        Path = filedialog.askdirectory(title="选择目标目录")
        if Path:
            self.DstPath.set(Path)

    def _Log(self, Text: str, Tag: str = "info"):
        self.LogText.config(state=tk.NORMAL)
        self.LogText.insert(tk.END, Text + "\n", Tag)
        self.LogText.see(tk.END)
        self.LogText.config(state=tk.DISABLED)

    def _ClearLog(self):
        self.LogText.config(state=tk.NORMAL)
        self.LogText.delete(1.0, tk.END)
        self.LogText.config(state=tk.DISABLED)

    def _UpdateProgress(self, Cur: int, Total: int):
        if Total > 0:
            Pct = (Cur / Total) * 100
            self.Progress.set(Pct)
            self.ProgressCount.set(f"{Cur}/{Total}")
            self.ProgressPct.set(f"{Pct:.1f}%")

    def _StartSync(self):
        if self.IsSyncing:
            return

        Src = self.SrcPath.get()
        Dst = self.DstPath.get()

        if not Src:
            messagebox.showwarning("警告", "请选择源目录")
            return
        if not Dst:
            messagebox.showwarning("警告", "请选择目标目录")
            return

        self.IsSyncing = True
        self.SyncBtn.config(state=tk.DISABLED)
        self._ClearLog()
        self.Progress.set(0)
        self.ProgressCount.set("0/0")
        self.ProgressPct.set("0%")
        self._Log("开始同步...")

        Thread = threading.Thread(target=self._DoSync, args=(Src, Dst))
        Thread.daemon = True
        Thread.start()

    def _DoSync(self, Src: str, Dst: str):
        try:
            def OnProgress(Cur, Total):
                self.Root.after(0, lambda c=Cur, t=Total: self._UpdateProgress(c, t))

            def OnLog(Msg, Tag):
                self.Root.after(0, lambda m=Msg, t=Tag: self._Log(m, t))

            Syncer = DirSyncer(Src, Dst, OnProgress, OnLog)
            Result = Syncer.Sync()
            self.Root.after(0, lambda: self._OnComplete(Result))
        except Exception as E:
            self.Root.after(0, lambda: self._OnError(str(E)))

    def _OnComplete(self, Result: SyncResult):
        self.Progress.set(100)
        self.ProgressPct.set("100%")

        self._Log(f"\n========== 同步完成 ==========")
        self._Log(f"添加: {len(Result.Added)} 个文件")
        self._Log(f"修改: {len(Result.Modified)} 个文件")
        self._Log(f"删除: {len(Result.Deleted)} 个文件")

        if Result.Added:
            self._Log("\n[添加的文件]", "added")
            for F in Result.Added:
                self._Log(f"  + {F}", "added")

        if Result.Modified:
            self._Log("\n[修改的文件]", "modified")
            for F in Result.Modified:
                self._Log(f"  ~ {F}", "modified")

        if Result.Deleted:
            self._Log("\n[删除的文件]", "deleted")
            for F in Result.Deleted:
                self._Log(f"  - {F}", "deleted")

        self.IsSyncing = False
        self.SyncBtn.config(state=tk.NORMAL)
        messagebox.showinfo("完成", f"同步完成！\n添加: {len(Result.Added)}\n修改: {len(Result.Modified)}\n删除: {len(Result.Deleted)}")

    def _OnError(self, Msg: str):
        self._Log(f"\n错误: {Msg}", "deleted")
        self.IsSyncing = False
        self.SyncBtn.config(state=tk.NORMAL)
        messagebox.showerror("错误", f"同步失败: {Msg}")

def RunGUI():
    Root = tk.Tk()
    DirSyncApp(Root)
    Root.mainloop()

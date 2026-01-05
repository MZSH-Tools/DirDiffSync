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
        self.IgnoreHidden = tk.BooleanVar(value=True)
        self.ForceReadonly = tk.BooleanVar(value=True)

        self._SetupUI()

    def _SetupUI(self):
        # 主容器使用 grid 布局
        MainFrame = ttk.Frame(self.Root, padding="10")
        MainFrame.pack(fill=tk.BOTH, expand=True)
        MainFrame.columnconfigure(0, weight=1)
        MainFrame.columnconfigure(1, weight=0)
        MainFrame.rowconfigure(3, weight=1)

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
        ProgressFrame = ttk.Frame(MainFrame)
        ProgressFrame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 5))
        ProgressFrame.columnconfigure(0, weight=1)
        self.ProgressBar = ttk.Progressbar(ProgressFrame, variable=self.Progress, maximum=100)
        self.ProgressBar.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ttk.Label(ProgressFrame, textvariable=self.ProgressCount).grid(row=0, column=1)
        ttk.Label(ProgressFrame, textvariable=self.ProgressPct).grid(row=0, column=2, padx=(5, 0))

        # 底部区域：选项 + 日志
        BottomFrame = ttk.Frame(MainFrame)
        BottomFrame.grid(row=3, column=0, columnspan=2, sticky="nsew")
        BottomFrame.columnconfigure(1, weight=1)
        BottomFrame.rowconfigure(0, weight=1)

        # 选项
        OptFrame = ttk.LabelFrame(BottomFrame, text="选项", padding="5")
        OptFrame.grid(row=0, column=0, sticky="ns", padx=(0, 5))
        ttk.Checkbutton(OptFrame, text="忽略隐藏目录", variable=self.IgnoreHidden).pack(anchor=tk.W)
        ttk.Checkbutton(OptFrame, text="处理只读文件", variable=self.ForceReadonly).pack(anchor=tk.W)

        # 日志
        LogFrame = ttk.LabelFrame(BottomFrame, text="同步日志", padding="5")
        LogFrame.grid(row=0, column=1, sticky="nsew")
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

        IgnoreHidden = self.IgnoreHidden.get()
        ForceReadonly = self.ForceReadonly.get()
        Thread = threading.Thread(target=self._DoSync, args=(Src, Dst, IgnoreHidden, ForceReadonly))
        Thread.daemon = True
        Thread.start()

    def _DoSync(self, Src: str, Dst: str, IgnoreHidden: bool, ForceReadonly: bool):
        try:
            def OnProgress(Cur, Total):
                self.Root.after(0, lambda c=Cur, t=Total: self._UpdateProgress(c, t))

            def OnLog(Msg, Tag):
                self.Root.after(0, lambda m=Msg, t=Tag: self._Log(m, t))

            Syncer = DirSyncer(Src, Dst, OnProgress, OnLog, IgnoreHidden, ForceReadonly)
            Result = Syncer.Sync()
            self.Root.after(0, lambda: self._OnComplete(Result))
        except Exception as E:
            self.Root.after(0, lambda: self._OnError(str(E)))

    def _OnComplete(self, Result: SyncResult):
        self.Progress.set(100)
        self.ProgressPct.set("100%")

        if Result.TotalCount() == 0:
            self._Log("\n--- 无修改 ---")
        else:
            self._Log(f"\n--- 完成: +{len(Result.Added)} ~{len(Result.Modified)} -{len(Result.Deleted)} ---")

        self.IsSyncing = False
        self.SyncBtn.config(state=tk.NORMAL)

    def _OnError(self, Msg: str):
        self._Log(f"\n错误: {Msg}", "deleted")
        self.IsSyncing = False
        self.SyncBtn.config(state=tk.NORMAL)
        messagebox.showerror("错误", f"同步失败: {Msg}")

def RunGUI():
    Root = tk.Tk()
    DirSyncApp(Root)
    Root.mainloop()

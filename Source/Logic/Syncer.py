import os
import shutil
from pathlib import Path
from dataclasses import dataclass, field

@dataclass
class SyncResult:
    """同步结果"""
    Added: list = field(default_factory=list)
    Modified: list = field(default_factory=list)
    Deleted: list = field(default_factory=list)

    def TotalCount(self):
        return len(self.Added) + len(self.Modified) + len(self.Deleted)

class DirSyncer:
    """目录同步器"""

    def __init__(self, SrcPath: str, DstPath: str, OnProgress=None, OnLog=None):
        self.SrcPath = Path(SrcPath)
        self.DstPath = Path(DstPath)
        self.OnProgress = OnProgress
        self.OnLog = OnLog
        self.Result = SyncResult()
        self.CurSubDir = ""
        self.CurNum = 0
        self.TotalNum = 0

    def _Log(self, Msg: str, Tag: str = "info"):
        if self.OnLog:
            self.OnLog(Msg, Tag)

    def _GetFileMap(self, DirPath: Path) -> dict:
        """遍历目录，返回相对路径到文件列表的映射"""
        Out = {}
        if not DirPath.exists():
            return Out
        for Root, Dirs, Files in os.walk(DirPath):
            RelPath = str(Path(Root).relative_to(DirPath))
            if RelPath == ".":
                RelPath = ""
            Out[RelPath] = list(Files)
        return Out

    def _AddFile(self, RelPath: str):
        """复制新文件"""
        SrcFile = self.SrcPath / self.CurSubDir / RelPath
        DstFile = self.DstPath / self.CurSubDir / RelPath
        DstFile.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SrcFile, DstFile)
        self.Result.Added.append(str(Path(self.CurSubDir) / RelPath))

    def _ModifyFile(self, RelPath: str):
        """覆盖已存在文件"""
        SrcFile = self.SrcPath / self.CurSubDir / RelPath
        DstFile = self.DstPath / self.CurSubDir / RelPath
        shutil.copy2(SrcFile, DstFile)
        self.Result.Modified.append(str(Path(self.CurSubDir) / RelPath))

    def _DeleteFile(self, RelPath: str):
        """删除多余文件"""
        DstFile = self.DstPath / self.CurSubDir / RelPath
        if DstFile.exists():
            DstFile.unlink()
            self.Result.Deleted.append(str(Path(self.CurSubDir) / RelPath))

    def _ReportProgress(self):
        if self.OnProgress:
            self.OnProgress(self.CurNum, self.TotalNum)

    def _CountFiles(self, FileMap: dict) -> int:
        return sum(len(Files) for Files in FileMap.values())

    def _ProcessDiff(self, SrcMap: dict, DstMap: dict, SubPath: str):
        """对比并同步指定子路径"""
        if SubPath in DstMap:
            for FileName in SrcMap[SubPath]:
                FullPath = str(Path(SubPath) / FileName) if SubPath else FileName
                if FileName in DstMap[SubPath]:
                    self._ModifyFile(FullPath)
                    DstMap[SubPath].remove(FileName)
                else:
                    self._AddFile(FullPath)
                self.CurNum += 1
                self._ReportProgress()
        else:
            for FileName in SrcMap[SubPath]:
                FullPath = str(Path(SubPath) / FileName) if SubPath else FileName
                self._AddFile(FullPath)
                self.CurNum += 1
                self._ReportProgress()

    def Sync(self, SubDirs: list = None) -> SyncResult:
        """执行同步"""
        self.Result = SyncResult()
        self.CurNum = 0
        self.TotalNum = 0

        if not SubDirs:
            SubDirs = [""]

        # 预计算总数：源文件数 + 目标独有文件数
        AllSrcFiles = set()
        AllDstFiles = set()
        for SubDir in SubDirs:
            self.CurSubDir = SubDir
            SrcMap = self._GetFileMap(self.SrcPath / SubDir)
            DstMap = self._GetFileMap(self.DstPath / SubDir)
            for SubPath, Files in SrcMap.items():
                for F in Files:
                    AllSrcFiles.add((SubDir, SubPath, F))
            for SubPath, Files in DstMap.items():
                for F in Files:
                    AllDstFiles.add((SubDir, SubPath, F))
        # 源文件都要处理，目标独有的要删除
        self.TotalNum = len(AllSrcFiles) + len(AllDstFiles - AllSrcFiles)

        # 执行同步
        for SubDir in SubDirs:
            self.CurSubDir = SubDir
            SrcMap = self._GetFileMap(self.SrcPath / SubDir)
            DstMap = self._GetFileMap(self.DstPath / SubDir)

            # 同步源目录文件
            for SubPath in SrcMap.keys():
                if not SrcMap[SubPath]:
                    continue
                self._ProcessDiff(SrcMap, DstMap, SubPath)

            # 删除多余文件
            for SubPath in DstMap.keys():
                if not DstMap[SubPath]:
                    continue
                for FileName in DstMap[SubPath]:
                    FullPath = str(Path(SubPath) / FileName) if SubPath else FileName
                    self._DeleteFile(FullPath)
                    self.CurNum += 1
                    self._ReportProgress()

        return self.Result

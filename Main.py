import sys
from Source.Logic.Syncer import DirSyncer
from Source.UI.GUI import RunGUI

def PrintUsage():
    print("目录对比同步工具")
    print("用法：")
    print("  GUI 模式: python Main.py")
    print("  命令行: python Main.py <源目录> <目标目录> [子目录...]")

def RunCLI(Src: str, Dst: str, SubDirs: list):
    print(f"源目录: {Src}")
    print(f"目标目录: {Dst}")
    if SubDirs:
        print(f"同步子目录: {', '.join(SubDirs)}")

    def OnProgress(Cur, Total):
        if Total > 0:
            Pct = (Cur / Total) * 100
            print(f"\r进度: {Pct:.1f}% ({Cur}/{Total})", end="", flush=True)

    Syncer = DirSyncer(Src, Dst, OnProgress)
    Result = Syncer.Sync(SubDirs if SubDirs else None)

    print("\n\n========== 同步完成 ==========")
    print(f"添加: {len(Result.Added)} 个文件")
    print(f"修改: {len(Result.Modified)} 个文件")
    print(f"删除: {len(Result.Deleted)} 个文件")

    if Result.Added:
        print("\n[添加的文件]")
        for F in Result.Added:
            print(f"  + {F}")

    if Result.Modified:
        print("\n[修改的文件]")
        for F in Result.Modified:
            print(f"  ~ {F}")

    if Result.Deleted:
        print("\n[删除的文件]")
        for F in Result.Deleted:
            print(f"  - {F}")

if __name__ == "__main__":
    if len(sys.argv) == 1:
        RunGUI()
    elif len(sys.argv) >= 3:
        Src = sys.argv[1]
        Dst = sys.argv[2]
        SubDirs = sys.argv[3:] if len(sys.argv) > 3 else []
        RunCLI(Src, Dst, SubDirs)
    else:
        PrintUsage()

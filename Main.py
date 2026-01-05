import os
import sys

# SourcePath = "C:\\Users\\NINO-2\\Desktop\\XVPDemo"
# TargetPath = "E:\\PerforceStreamProjects\\XVPDemo"
# OverridePathArray = [
#     "Config"
# ]

if len(sys.argv) > 2 :
    SourcePath = sys.argv[1]
    print(SourcePath)
    TargetPath = sys.argv[2]
    print(TargetPath)
    OverridePathArray = []
    for arg in sys.argv[3:]:
        OverridePathArray.append(arg)
        print(arg)

def GetFilesList(CurPath):
    Out = dict()
    for root,dirs,files in os.walk(CurPath):
        if len(root) > len(CurPath) and root[len(CurPath)] == "\\":
            Out[root[len(CurPath)+1:]] = files
        else:
             Out[root[len(CurPath):]] = files
        # print(root)
    return Out

def AddFileToPerforce(FilePath):
    SourceFilePath = os.path.join(SourcePath, OverridePath, FilePath)
    TargetFilePath = os.path.join(TargetPath, OverridePath, FilePath)
    # print("Add---" + TargetFilePath)
    os.system("copy " + SourceFilePath + " " + TargetFilePath)
    os.system("p4 add " + TargetFilePath)

def OverrideFileToPerforce(FilePath):
    SourceFilePath = os.path.join(SourcePath, OverridePath, FilePath)
    TargetFilePath = os.path.join(TargetPath, OverridePath, FilePath)
    # print("Override---" + TargetFilePath)
    # print(TargetPath)
    # print(OverridePath)
    # print(FilePath)
    os.system("p4 edit " + TargetFilePath)
    os.system("copy " + SourceFilePath + " " + TargetFilePath)

def DeleteFileToPerforce(FilePath):
    DeleteFilePath = os.path.join(TargetPath, OverridePath, FilePath)
    # print("Delete---" + DeleteFilePath)
    os.system("p4 delete " + DeleteFilePath)

def CheckDiff(SourceFileList, TargetFileList, CheckPath):
    if CheckPath in TargetFileList:
        for FilePath in SourceFileList[CheckPath]:
            if FilePath in TargetFileList[CheckPath]:
                OverrideFileToPerforce(os.path.join(CheckPath, FilePath))
                TargetFileList[CheckPath].remove(FilePath)
            else:
                AddFileToPerforce(os.path.join(CheckPath, FilePath))
    else:
        for file in SourceFileList[CheckPath]:
            AddFileToPerforce(os.path.join(CheckPath, file))

if __name__ == '__main__':
    # if len(sys.argv) > 2 :
    for OverridePath in OverridePathArray:

        SourceFileList = GetFilesList(os.path.join(SourcePath, OverridePath))
        TargetFileList = GetFilesList(os.path.join(TargetPath, OverridePath))
        for key in SourceFileList.keys():
            if SourceFileList[key] == []:
                continue
            CheckDiff(SourceFileList, TargetFileList, key)
        for key in TargetFileList.keys():
            if TargetFileList[key] == []:
                continue
            for file in TargetFileList[key]:
                DeleteFileToPerforce(os.path.join(key, file))



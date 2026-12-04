# 06 ASCII 路径复跑

目的：排除中文路径对导入与文件读写的影响。

命令：

    if (Test-Path C:\tmp\v2160) { Remove-Item -Recurse -Force C:\tmp\v2160 }
    New-Item -ItemType Directory -Force -Path C:\tmp\v2160 | Out-Null
    Copy-Item -Path <仓库根>\* -Destination C:\tmp\v2160 -Recurse -Force
    cd C:\tmp\v2160
    python -m pytest -p no:cacheprovider

输出：

    COPIED_FILES=66
    ........................................................................ [ 67%]
    ..................................                                       [100%]
    MATRIX_CELLS=21 PASSED=21
    106 passed in 47.34s

末行：106 passed in 47.34s
退出码：0

说明：把整个工程复制到纯 ASCII 路径后全量复跑，与中文路径下的结果一致。

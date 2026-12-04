# 06 ASCII 路径复跑

目的：排除中文路径对导入与文件读写的影响。

命令：

    if (Test-Path C:\tmp\v2160) { Remove-Item -Recurse -Force C:\tmp\v2160 }
    robocopy <仓库根> C:\tmp\v2160 /MIR /XD .git __pycache__ .pytest_cache
    cd C:\tmp\v2160
    python -m pytest -p no:cacheprovider

输出：

    COPIED=53
    ........................................................................ [ 57%]
    ......................................................                   [100%]
    MATRIX_CELLS=21 PASSED=21
    126 passed in 45.49s

末行：126 passed in 45.49s
退出码：0

说明：把整个工程（53 个受管文件）复制到纯 ASCII 路径后全量复跑，用例数与末行
和中文路径下的 126 passed 一致，说明中文路径没有引入导入或编码差异。
# 06 ASCII 路径复跑

目的：排除中文路径对导入与文件读写的影响。

命令：

    if (Test-Path C:\tmp\v2160b) { Remove-Item -Recurse -Force C:\tmp\v2160b }
    robocopy <仓库根> C:\tmp\v2160b /MIR /XD .git __pycache__ .pytest_cache
    cd C:\tmp\v2160b
    python -m pytest -p no:cacheprovider

输出：

    COPIED=56
    ........................................................................ [ 54%]
    .............................................................            [100%]
    MATRIX_CELLS=28 PASSED=28
    133 passed in 15.98s

末行：133 passed in 15.98s
退出码：0

说明：把整个工程（56 个受管文件）复制到纯 ASCII 路径后全量复跑，用例数与末行
和中文路径下的 133 passed 一致，MATRIX_CELLS 同样是 28，说明中文路径没有引入
导入或编码差异。

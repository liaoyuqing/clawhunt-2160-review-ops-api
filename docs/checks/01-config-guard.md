# 01 配置守卫

命令（PowerShell，工作目录为仓库根）：

    Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
    python scripts/probe_config.py

输出：

    CASE 全部缺失 -> ConfigError: 缺少必需环境变量: DATABASE_URL, REVIEW_CONTENT_SCHEMA_FILE, REVIEW_IAM_MODE, REVIEW_IAM_STUB_FILE, REVIEW_MAX_PAGE_SIZE, REVIEW_PAGE_SIZE
    CASE 仅缺 DATABASE_URL -> ConfigError: 缺少必需环境变量: DATABASE_URL
    CASE page_size 非整数 -> ConfigError: 环境变量 REVIEW_PAGE_SIZE 必须是整数，收到 'abc'
    CONFIG_CASES=3 UNEXPECTED=0

末行：CONFIG_CASES=3 UNEXPECTED=0
退出码：0

说明：三个用例分别覆盖「全空」「缺一个」「取值非法」。三种情况都抛 ConfigError
而不是回落到默认值，与 app/config.py 里 REQUIRED_ENV_VARS 的声明一致。

# 01 配置守卫

命令（PowerShell，工作目录为仓库根）：

    Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
    $env:PYTHONIOENCODING="utf-8"
    python scripts/probe_config.py

输出：

    CASE 全部缺失 -> ConfigError: 缺少必需环境变量: DATABASE_URL, REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS, REVIEW_ACTOR_SIGNING_KEY, REVIEW_CONTENT_SCHEMA_FILE, REVIEW_IAM_MODE, REVIEW_IAM_STUB_FILE, REVIEW_MAX_PAGE_SIZE, REVIEW_PAGE_SIZE
    CASE 仅缺 DATABASE_URL -> ConfigError: 缺少必需环境变量: DATABASE_URL
    CASE page_size 非整数 -> ConfigError: 环境变量 REVIEW_PAGE_SIZE 必须是整数，收到 "abc"
    CASE 签名密钥过短 -> ConfigError: REVIEW_ACTOR_SIGNING_KEY 长度必须 >= 32 个字符，当前 31
    CASE 时钟容差越界 -> ConfigError: REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS 必须在 1..300 之间，收到 301
    CONFIG_CASES=5 UNEXPECTED=0

末行：CONFIG_CASES=5 UNEXPECTED=0
退出码：0

八个必填变量（app/config.py 的 REQUIRED_ENV_VARS，缺一个都不启动）：

    DATABASE_URL
    REVIEW_IAM_MODE
    REVIEW_IAM_STUB_FILE
    REVIEW_CONTENT_SCHEMA_FILE
    REVIEW_PAGE_SIZE
    REVIEW_MAX_PAGE_SIZE
    REVIEW_ACTOR_SIGNING_KEY
    REVIEW_ACTOR_CLOCK_TOLERANCE_SECONDS

说明：五条用例分别覆盖「全空」「缺一个」「取值非法」「密钥过短」「容差越界」。
五种情况都抛 ConfigError 而不是回落到默认值。签名密钥没有任何代码内默认值，
长度不足 32 直接拒绝启动；进程启动摘要（Settings.describe）只说明用了哪种签名
算法，不包含密钥本身。
# ============================================================
# smart_assistant 一键启动脚本（开发/演示用）
# 按顺序启动 5 个服务，每个服务开独立 PowerShell 窗口
# 用法：在项目根目录执行  .\start_all.ps1
# ============================================================

$root = $PSScriptRoot

Write-Host "=== 检查 .env ===" -ForegroundColor Cyan
if (-not (Test-Path "$root\.env")) {
    Write-Host "未找到 .env，请先复制 .env.example 为 .env 并填入模型密钥" -ForegroundColor Red
    exit 1
}

# 校验模型密钥是否仍为占位符
$envContent = Get-Content "$root\.env" -Raw
if ($envContent -match 'DASHSCOPE_API_KEY=\s*sk-xxxx') {
    Write-Host "警告: DASHSCOPE_API_KEY 仍是占位符(sk-xxxx)，模型调用会失败，请填入真实密钥" -ForegroundColor Yellow
}

function Start-Svc($dir, $cmd, $title) {
    Write-Host "启动 $title ..." -ForegroundColor Green
    Start-Process powershell -ArgumentList @(
        "-NoExit", "-Command",
        "`$host.UI.RawUI.WindowTitle='$title'; Set-Location '$dir'; $cmd"
    )
}

# 1. 启动顺序：rag -> mcp -> langgraph -> main -> 前端
#    每个服务启动后等待几秒，让端口就绪
Start-Svc "$root\rag_api_service" "uv run python run.py" "RAG :8011"
Start-Sleep -Seconds 4

Start-Svc "$root\mcp_service" "uv run python run.py" "MCP :8010"
Start-Sleep -Seconds 2

Start-Svc "$root\langgraph_service" "uv run python run.py" "LangGraph :2024"
Start-Sleep -Seconds 3

Start-Svc "$root\main_service" "uv run python run.py" "Main :8000"
Start-Sleep -Seconds 2

Start-Svc "$root\chat-ai-ui-main" "npm run dev" "Frontend :5173"

Write-Host ""
Write-Host "=== 服务已启动 ===" -ForegroundColor Cyan
Write-Host "前端: http://localhost:5173"
Write-Host "默认账号: root / admin123"
Write-Host "关闭服务: 分别关闭各窗口，或执行 .\stop_all.ps1"
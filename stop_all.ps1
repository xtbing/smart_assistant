# ============================================================
# smart_assistant 一键停止脚本
# 按端口结束 5 个服务的进程
# 用法：在项目根目录执行  .\stop_all.ps1
# ============================================================

$ports = @(8000, 8010, 8011, 2024, 5173)

foreach ($port in $ports) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
        foreach ($c in $conns) {
            $procId = $c.OwningProcess
            try {
                $p = Get-Process -Id $procId -ErrorAction SilentlyContinue
                if ($p) {
                    Write-Host "结束端口 $port 进程: $($p.ProcessName) (PID $procId)" -ForegroundColor Yellow
                    Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
                }
            } catch {
                Write-Host "端口 $port 进程 PID $procId 结束失败" -ForegroundColor Red
            }
        }
    } else {
        Write-Host "端口 $port 无监听进程" -ForegroundColor DarkGray
    }
}

Write-Host "已尝试停止所有服务。" -ForegroundColor Cyan
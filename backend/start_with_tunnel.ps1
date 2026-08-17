# Start Backend with Localtunnel for Instagram Graph API
# This creates a public HTTPS URL that tunnels to localhost:8000

Write-Host "🚀 Starting Social Media Backend with HTTPS Tunnel..." -ForegroundColor Green
Write-Host ""

# Check if backend is already running
$existingProcess = Get-Process | Where-Object {$_.ProcessName -like "*python*" -and $_.MainWindowTitle -like "*uvicorn*"}
if ($existingProcess) {
    Write-Host "⚠️  Backend already running. Stopping..." -ForegroundColor Yellow
    Stop-Process -Name python -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
}

# Start backend in background
Write-Host "1️⃣  Starting FastAPI backend on port 8000..." -ForegroundColor Cyan
$backendPath = $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$backendPath'; conda run --no-capture-output -n postpilot python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

Write-Host "   ✅ Backend starting..." -ForegroundColor Green
Start-Sleep -Seconds 5

# Start localtunnel
Write-Host ""
Write-Host "2️⃣  Creating HTTPS tunnel with Localtunnel..." -ForegroundColor Cyan
Write-Host "   This will generate a public URL for Instagram OAuth" -ForegroundColor Gray
Write-Host ""

# Run localtunnel and capture the URL
$tunnelProcess = Start-Process npx -ArgumentList "localtunnel", "--port", "8000" -PassThru -NoNewWindow -RedirectStandardOutput "tunnel_url.txt"

Start-Sleep -Seconds 3

# Try to read the tunnel URL
if (Test-Path "tunnel_url.txt") {
    $tunnelUrl = Get-Content "tunnel_url.txt" -Raw
    if ($tunnelUrl -match "https://[^\s]+") {
        $url = $matches[0]
        Write-Host "   ✅ Tunnel URL: $url" -ForegroundColor Green
        Write-Host ""
        Write-Host "📝 IMPORTANT: Update your Meta App settings:" -ForegroundColor Yellow
        Write-Host "   1. Go to: https://developers.facebook.com/apps/1293807152351577/" -ForegroundColor White
        Write-Host "   2. Navigate to: Instagram → Business Login → Settings" -ForegroundColor White
        Write-Host "   3. Set Redirect URI to: $url/api/v1/social-accounts/connect/callback" -ForegroundColor White
        Write-Host ""
        Write-Host "   Then update your .env file:" -ForegroundColor Yellow
        Write-Host "   META_REDIRECT_URI=$url/api/v1/social-accounts/connect/callback" -ForegroundColor White
        Write-Host ""
    }
}

Write-Host "🎯 Services Running:" -ForegroundColor Green
Write-Host "   Backend: http://localhost:8000" -ForegroundColor White
Write-Host "   Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host "   Tunnel: Running (check output above)" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop all services" -ForegroundColor Gray
Write-Host ""

# Keep script running
Wait-Process -Id $tunnelProcess.Id

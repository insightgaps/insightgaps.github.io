$edgePath = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edgePath)) { $edgePath = "C:\Program Files\Microsoft\Edge\Application\msedge.exe" }
$port = 9460
$outDir = "C:\Users\ah_an\.gemini\antigravity\brain\4a92c190-a83c-49eb-b9c1-912cbb91bd57"

$edgeProc = Start-Process -FilePath $edgePath -ArgumentList @(
    "--headless=new",
    "--remote-debugging-port=$port",
    "--disable-gpu",
    "https://www.insightgaps.com/investigations/the-impunity-machine/"
) -PassThru
Start-Sleep -Seconds 3

try {
    $targets = Invoke-RestMethod -Uri "http://127.0.0.1:$port/json/list"
    $pageTarget = $targets | Where-Object { $_.type -eq "page" } | Select-Object -First 1
    $ws = New-Object System.Net.WebSockets.ClientWebSocket
    $ct = New-Object System.Threading.CancellationToken
    $ws.ConnectAsync([Uri]$pageTarget.webSocketDebuggerUrl, $ct).Wait()

    function Send-CDP($method, $params) {
        $msg = @{ id = [int](Get-Random); method = $method; params = $params } | ConvertTo-Json -Depth 8
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($msg)
        $ws.SendAsync((New-Object System.ArraySegment[byte] -ArgumentList @(,$bytes)), [System.Net.WebSockets.WebSocketMessageType]::Text, $true, $ct).Wait()
        $ms = New-Object System.IO.MemoryStream
        $buffer = New-Object byte[] 65536
        do {
            $segment = New-Object System.ArraySegment[byte] -ArgumentList @(,$buffer)
            $res = $ws.ReceiveAsync($segment, $ct).Result
            $ms.Write($buffer, 0, $res.Count)
        } while (-not $res.EndOfMessage)
        return [System.Text.Encoding]::UTF8.GetString($ms.ToArray())
    }

    function Save-Screenshot($filename) {
        $res = Send-CDP "Page.captureScreenshot" @{ format = "png" }
        $json = $res | ConvertFrom-Json
        if ($json.result.data) {
            $bytes = [System.Convert]::FromBase64String($json.result.data)
            [System.IO.File]::WriteAllBytes("$outDir\$filename", $bytes)
            Write-Host "Saved: $outDir\$filename"
        } else {
            Write-Host "Screenshot failed: $res"
        }
    }

    # 1. Desktop 1920x998 - Live Impunity Machine
    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 1920; height = 998; deviceScaleFactor = 1; mobile = $false } | Out-Null
    Start-Sleep -Seconds 2

    $evalCheck = Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        const boatStage = document.querySelector('.boat-stage');
        return {
            hasBoatStage: !!boatStage,
            heroStat: document.getElementById('boat-hero-stat') ? document.getElementById('boat-hero-stat').textContent : 'none',
            activeScene: document.querySelector('.boat-scene.is-active') ? document.querySelector('.boat-scene.is-active').id : 'none'
        };
    })()
'@; returnByValue = $true }
    Write-Host "Live Impunity Check: $evalCheck"
    Save-Screenshot "live_impunity_desktop_scene1.png"

    # Click dot 5 on live Impunity
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[4].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "live_impunity_desktop_scene5.png"

    # 2. Desktop 1920x998 - Live Blood Routes
    Send-CDP "Page.navigate" @{ url = "https://www.insightgaps.com/investigations/blood-routes/" } | Out-Null
    Start-Sleep -Seconds 3

    # Click dot 2 (scene 2 - pedestrian bar fix)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[1].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "live_blood_desktop_scene2.png"

    $ws.CloseAsync([System.Net.WebSockets.WebSocketCloseStatus]::NormalClosure, "Done", $ct).Wait()
}
finally {
    if ($edgeProc -and -not $edgeProc.HasExited) { Stop-Process -Id $edgeProc.Id -Force }
}

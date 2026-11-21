$edgePath = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edgePath)) { $edgePath = "C:\Program Files\Microsoft\Edge\Application\msedge.exe" }
$port = 9454
$edgeProc = Start-Process -FilePath $edgePath -ArgumentList @("--headless=new", "--remote-debugging-port=$port", "http://localhost:8765/investigations/blood-routes/") -PassThru
Start-Sleep -Seconds 2

try {
    $targets = Invoke-RestMethod -Uri "http://127.0.0.1:$port/json/list"
    $pageTarget = $targets | Where-Object { $_.type -eq "page" } | Select-Object -First 1
    $wsUrl = $pageTarget.webSocketDebuggerUrl
    $ws = New-Object System.Net.WebSockets.ClientWebSocket
    $ct = New-Object System.Threading.CancellationToken
    $ws.ConnectAsync([Uri]$wsUrl, $ct).Wait()

    function Send-CDP($method, $params) {
        $msg = @{ id = [int](Get-Random); method = $method; params = $params } | ConvertTo-Json -Depth 6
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

    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 1920; height = 998; deviceScaleFactor = 1; mobile = $false } | Out-Null
    Start-Sleep -Seconds 1

    # Click dot 2 (idx 1)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[1].click()" } | Out-Null
    Start-Sleep -Seconds 1

    $res1 = Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        return {
            scrollY: window.scrollY,
            activeScene: document.querySelector('.boat-scene.is-active') ? document.querySelector('.boat-scene.is-active').id : 'none',
            heroStat: document.getElementById('boat-hero-stat').textContent,
            title: document.getElementById('boat-title').textContent
        };
    })()
'@; returnByValue = $true }
    Write-Host "After clicking Dot 2: $res1"

    # Click dot 3 (idx 2)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[2].click()" } | Out-Null
    Start-Sleep -Seconds 1

    $res2 = Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        return {
            scrollY: window.scrollY,
            activeScene: document.querySelector('.boat-scene.is-active') ? document.querySelector('.boat-scene.is-active').id : 'none',
            heroStat: document.getElementById('boat-hero-stat').textContent,
            title: document.getElementById('boat-title').textContent
        };
    })()
'@; returnByValue = $true }
    Write-Host "After clicking Dot 3: $res2"

    $ws.CloseAsync([System.Net.WebSockets.WebSocketCloseStatus]::NormalClosure, "Done", $ct).Wait()
}
finally {
    if ($edgeProc -and -not $edgeProc.HasExited) { Stop-Process -Id $edgeProc.Id -Force }
}

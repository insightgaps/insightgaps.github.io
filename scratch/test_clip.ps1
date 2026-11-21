$edgePath = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edgePath)) { $edgePath = "C:\Program Files\Microsoft\Edge\Application\msedge.exe" }
$port = 9449
$edgeProc = Start-Process -FilePath $edgePath -ArgumentList @("--headless=new", "--remote-debugging-port=$port", "about:blank") -PassThru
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

    function Eval-JS($expr) {
        $res = Send-CDP "Runtime.evaluate" @{ expression = $expr; returnByValue = $true }
        $json = $res | ConvertFrom-Json
        return $json.result.result.value
    }

    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 1920; height = 998; deviceScaleFactor = 1; mobile = $false } | Out-Null
    Send-CDP "Page.navigate" @{ url = "http://localhost:8765/investigations/blood-routes/" } | Out-Null
    Start-Sleep -Seconds 2

    # Apply clip / visible
    Eval-JS @"
    document.documentElement.style.overflowX = 'clip';
    document.documentElement.style.overflowY = 'visible';
    document.body.style.overflowX = 'clip';
    document.body.style.overflowY = 'visible';
    document.querySelector('.visual-essay-stream').style.overflow = 'visible';
    document.querySelector('.visual-essay-stream').style.overflowX = 'clip';
"@ | Out-Null

    Eval-JS "window.scrollTo(0, 1500); window.dispatchEvent(new Event('scroll'));" | Out-Null
    Start-Sleep -Milliseconds 500

    $res = Eval-JS @"
    JSON.stringify({
        scrollY: window.scrollY,
        stageRect: document.querySelector('.boat-stage').getBoundingClientRect()
    })
"@
    Write-Host "Result with clip/visible:"
    Write-Host $res

    $ws.CloseAsync([System.Net.WebSockets.WebSocketCloseStatus]::NormalClosure, "Done", $ct).Wait()
}
finally {
    if ($edgeProc -and -not $edgeProc.HasExited) { Stop-Process -Id $edgeProc.Id -Force }
}

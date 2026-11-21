$edgePath = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edgePath)) { $edgePath = "C:\Program Files\Microsoft\Edge\Application\msedge.exe" }
$port = 9485
$outDir = "C:\Users\ah_an\.gemini\antigravity\brain\4a92c190-a83c-49eb-b9c1-912cbb91bd57"

$edgeProc = Start-Process -FilePath $edgePath -ArgumentList @(
    "--headless=new",
    "--remote-debugging-port=$port",
    "--disable-gpu",
    "http://127.0.0.1:8889/investigations/the-missing-variable/"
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

    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 1920; height = 998; deviceScaleFactor = 1; mobile = $false } | Out-Null
    Start-Sleep -Seconds 1

    # Scroll directly to bottom and open evidence
    $scrollRes = Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        const app = document.getElementById('evidence');
        if (app) {
            app.open = true;
            const topPos = app.getBoundingClientRect().top + window.pageYOffset;
            window.scrollTo({ top: topPos, behavior: 'instant' });
            return { topPos: topPos, pageY: window.pageYOffset, isOpen: app.open };
        }
        return { error: 'no evidence element' };
    })()
'@; returnByValue = $true }
    Write-Host "Scroll result: $scrollRes"
    Start-Sleep -Seconds 1
    Save-Screenshot "hub_desktop_evidence.png"

    $ws.CloseAsync([System.Net.WebSockets.WebSocketCloseStatus]::NormalClosure, "Done", $ct).Wait()
}
finally {
    if ($edgeProc -and -not $edgeProc.HasExited) { Stop-Process -Id $edgeProc.Id -Force }
}

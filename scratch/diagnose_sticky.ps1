$edgePath = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edgePath)) { $edgePath = "C:\Program Files\Microsoft\Edge\Application\msedge.exe" }
$port = 9450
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

    Send-CDP "Page.navigate" @{ url = "http://localhost:8765/investigations/blood-routes/" } | Out-Null
    Start-Sleep -Seconds 2

    $check = Eval-JS @"
    (function(){
        // Check all elements from html to boat-stage
        let cur = document.querySelector('.boat-stage');
        let out = [];
        while (cur) {
            let cs = window.getComputedStyle(cur);
            out.push({
                tag: cur.tagName,
                id: cur.id,
                cls: cur.className,
                overflow: cs.overflow,
                overflowX: cs.overflowX,
                overflowY: cs.overflowY,
                position: cs.position,
                height: cs.height,
                transform: cs.transform,
                perspective: cs.perspective,
                contain: cs.contain
            });
            cur = cur.parentElement;
        }
        return JSON.stringify(out, null, 2);
    })()
"@
    Write-Host "Full Ancestor Chain Style Inspection:"
    Write-Host $check

    $ws.CloseAsync([System.Net.WebSockets.WebSocketCloseStatus]::NormalClosure, "Done", $ct).Wait()
}
finally {
    if ($edgeProc -and -not $edgeProc.HasExited) { Stop-Process -Id $edgeProc.Id -Force }
}

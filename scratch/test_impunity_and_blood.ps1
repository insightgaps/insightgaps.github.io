$edgePath = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edgePath)) { $edgePath = "C:\Program Files\Microsoft\Edge\Application\msedge.exe" }
$port = 9456
$outDir = "C:\Users\ah_an\.gemini\antigravity\brain\4a92c190-a83c-49eb-b9c1-912cbb91bd57"

$edgeProc = Start-Process -FilePath $edgePath -ArgumentList @(
    "--headless=new",
    "--remote-debugging-port=$port",
    "--disable-gpu",
    "http://127.0.0.1:8888/investigations/the-impunity-machine/"
) -PassThru
Start-Sleep -Seconds 2

try {
    $targets = Invoke-RestMethod -Uri "http://127.0.0.1:$port/json/list"
    $pageTarget = $targets | Where-Object { $_.type -eq "page" } | Select-Object -First 1
    $wsUrl = $pageTarget.webSocketDebuggerUrl
    $ws = New-Object System.Net.WebSockets.ClientWebSocket
    $ct = New-Object System.Threading.CancellationToken
    $ws.ConnectAsync([Uri]$wsUrl, $ct).Wait()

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

    # 1. Desktop 1920x998 - Impunity Machine
    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 1920; height = 998; deviceScaleFactor = 1; mobile = $false } | Out-Null
    Start-Sleep -Seconds 1

    Write-Host "=== TEST IMPUNITY MACHINE (1920x998) ==="
    # Scene 1
    $eval1 = Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        return {
            overflow: document.documentElement.scrollWidth > window.innerWidth,
            activeScene: document.querySelector('.boat-scene.is-active') ? document.querySelector('.boat-scene.is-active').id : 'none',
            heroStat: document.getElementById('boat-hero-stat').textContent,
            title: document.getElementById('boat-title').textContent,
            narration: document.getElementById('boat-narration-text').textContent
        };
    })()
'@; returnByValue = $true }
    Write-Host "Scene 1: $eval1"
    Save-Screenshot "impunity_desktop_scene1.png"

    # Click Dot 2
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[1].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "impunity_desktop_scene2.png"

    # Click Dot 3
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[2].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "impunity_desktop_scene3.png"

    # Click Dot 4
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[3].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "impunity_desktop_scene4.png"

    # Click Dot 5
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[4].click()" } | Out-Null
    Start-Sleep -Seconds 1
    $eval5 = Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        return {
            activeScene: document.querySelector('.boat-scene.is-active') ? document.querySelector('.boat-scene.is-active').id : 'none',
            heroStat: document.getElementById('boat-hero-stat').textContent,
            title: document.getElementById('boat-title').textContent,
            narration: document.getElementById('boat-narration-text').textContent,
            nextHref: document.getElementById('boat-next-link').getAttribute('href')
        };
    })()
'@; returnByValue = $true }
    Write-Host "Scene 5: $eval5"
    Save-Screenshot "impunity_desktop_scene5.png"

    # Scroll to Evidence Appendix and expand it
    Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        const app = document.getElementById('evidence');
        if (app) {
            app.open = true;
            app.scrollIntoView({ behavior: 'instant', block: 'start' });
        }
    })()
'@ } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "impunity_desktop_evidence.png"

    # 2. Mobile 390x844 - Impunity Machine
    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 390; height = 844; deviceScaleFactor = 2; mobile = $true } | Out-Null
    Send-CDP "Runtime.evaluate" @{ expression = "window.scrollTo(0, 0)" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "impunity_mobile_scene1.png"

    # 3. Check Blood Routes on Desktop 1920x998
    Write-Host "=== TEST BLOOD ROUTES (1920x998) ==="
    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 1920; height = 998; deviceScaleFactor = 1; mobile = $false } | Out-Null
    Send-CDP "Page.navigate" @{ url = "http://127.0.0.1:8888/investigations/blood-routes/" } | Out-Null
    Start-Sleep -Seconds 2

    # Click Dot 2 (Rush - scene 2)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[1].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "blood_desktop_scene2_fix.png"

    # Click Dot 4 (Phoenix - scene 4: check empty bottom fix)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[3].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "blood_desktop_scene4_fix.png"

    $ws.CloseAsync([System.Net.WebSockets.WebSocketCloseStatus]::NormalClosure, "Done", $ct).Wait()
}
finally {
    if ($edgeProc -and -not $edgeProc.HasExited) { Stop-Process -Id $edgeProc.Id -Force }
}

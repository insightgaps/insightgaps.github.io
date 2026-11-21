$edgePath = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edgePath)) { $edgePath = "C:\Program Files\Microsoft\Edge\Application\msedge.exe" }
$port = 9480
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

    # 1. Desktop 1920x998 - Hub Scene 1
    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 1920; height = 998; deviceScaleFactor = 1; mobile = $false } | Out-Null
    Start-Sleep -Seconds 1

    $check1 = Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        const boatStage = document.querySelector('.boat-stage');
        const heroStat = document.getElementById('boat-hero-stat') ? document.getElementById('boat-hero-stat').textContent : 'none';
        const activeScene = document.querySelector('.boat-scene.is-active') ? document.querySelector('.boat-scene.is-active').id : 'none';
        const overflow = document.documentElement.scrollWidth > window.innerWidth;
        return { hasBoatStage: !!boatStage, heroStat: heroStat, activeScene: activeScene, overflow: overflow };
    })()
'@; returnByValue = $true }
    Write-Host "Hub Desktop Scene 1: $check1"
    Save-Screenshot "hub_desktop_scene1.png"

    # Click dot 2 (Scene 2: Cause 1 Blood Routes)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[1].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "hub_desktop_scene2.png"

    # Click dot 3 (Scene 3: Cause 2 Impunity Machine)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[2].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "hub_desktop_scene3.png"

    # Click dot 4 (Scene 4: Cause 3 Lead Belt)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[3].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "hub_desktop_scene4.png"

    # Click dot 5 (Scene 5: The Merged Verdict & 3 Portals)
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[4].click()" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "hub_desktop_scene5.png"

    # 2. Scroll to Evidence Appendix on Desktop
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
    Save-Screenshot "hub_desktop_evidence.png"

    # 3. Mobile 390x844 - Hub Scene 1 & Scene 5
    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 390; height = 844; deviceScaleFactor = 2; mobile = $true } | Out-Null
    Send-CDP "Runtime.evaluate" @{ expression = "window.scrollTo(0,0); document.querySelectorAll('.boat-rail-dot')[0].click();" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "hub_mobile_scene1.png"

    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[4].click();" } | Out-Null
    Start-Sleep -Seconds 1
    Save-Screenshot "hub_mobile_scene5.png"

    # 4. Verify Lead Belt Scene 2 Bar Color
    Send-CDP "Page.navigate" @{ url = "http://127.0.0.1:8889/investigations/the-lead-belt/" } | Out-Null
    Start-Sleep -Seconds 2
    Send-CDP "Emulation.setDeviceMetricsOverride" @{ width = 1920; height = 998; deviceScaleFactor = 1; mobile = $false } | Out-Null
    Send-CDP "Runtime.evaluate" @{ expression = "document.querySelectorAll('.boat-rail-dot')[1].click()" } | Out-Null
    Start-Sleep -Seconds 1
    $barCheck = Send-CDP "Runtime.evaluate" @{ expression = @'
    (() => {
        const jatBar = document.getElementById('scrub-lead-jat');
        return {
            fill: jatBar ? jatBar.getAttribute('fill') : 'none'
        };
    })()
'@; returnByValue = $true }
    Write-Host "Lead Belt Bar 3 Check: $barCheck"
    Save-Screenshot "lead_belt_scene2_bar3_fixed.png"

    $ws.CloseAsync([System.Net.WebSockets.WebSocketCloseStatus]::NormalClosure, "Done", $ct).Wait()
}
finally {
    if ($edgeProc -and -not $edgeProc.HasExited) { Stop-Process -Id $edgeProc.Id -Force }
}

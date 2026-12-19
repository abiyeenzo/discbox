"""Windows Mobile Hotspot through the WinRT tethering API (PowerShell 5.1)."""
from __future__ import annotations

import re
import secrets
import string
import subprocess
import sys

SAFE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")

PRELUDE = r"""
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$ops = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
$asOp = ($ops | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asAction = ($ops | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function AwaitOp($t, $type) { $m = $asOp.MakeGenericMethod($type); $x = $m.Invoke($null, @($t)); $x.Wait(-1) | Out-Null; $x.Result }
function AwaitAction($t) { $x = $asAction.Invoke($null, @($t)); $x.Wait(-1) | Out-Null }
$prof = [Windows.Networking.Connectivity.NetworkInformation,Windows.Networking.Connectivity,ContentType=WindowsRuntime]::GetInternetConnectionProfile()
if ($null -eq $prof) { Write-Output 'ERR:no-internet'; exit 2 }
$mgr = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager,Windows.Networking.NetworkOperators,ContentType=WindowsRuntime]::CreateFromConnectionProfile($prof)
$resType = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult,Windows.Networking.NetworkOperators,ContentType=WindowsRuntime]
"""

START = r"""
$cfg = New-Object Windows.Networking.NetworkOperators.NetworkOperatorTetheringAccessPointConfiguration
$cfg.Ssid = '{ssid}'
$cfg.Passphrase = '{password}'
AwaitAction ($mgr.ConfigureAccessPointAsync($cfg))
$r = AwaitOp ($mgr.StartTetheringAsync()) $resType
Write-Output ('RESULT:' + $r.Status)
"""

STOP = r"""
$r = AwaitOp ($mgr.StopTetheringAsync()) $resType
Write-Output ('RESULT:' + $r.Status)
"""


def new_password(n: int = 10) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(n))


def build_script(action: str, ssid: str = "", password: str = "") -> str:
    if action == "stop":
        return PRELUDE + STOP
    if action != "start":
        raise ValueError(action)
    if not SAFE.match(ssid):
        raise ValueError("SSID: letters, digits, - and _ only (32 max)")
    if not (8 <= len(password) <= 63) or not SAFE.match(password.replace(" ", "_")):
        raise ValueError("Password: 8 to 63 letters, digits, - or _")
    return PRELUDE + START.format(ssid=ssid, password=password)


def run(action: str, ssid: str = "", password: str = "") -> tuple[bool, str]:
    """Returns (ok, message)."""
    if sys.platform != "win32":
        return False, "The hotspot is only available on Windows."
    script = build_script(action, ssid, password)
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, text=True, timeout=60, creationflags=0x08000000,
        )
    except (OSError, subprocess.SubprocessError) as e:
        return False, f"PowerShell failed: {e}"
    text = out.stdout.strip()
    if "ERR:no-internet" in text:
        return False, "Connect the PC to the internet (Wi-Fi or Ethernet) first, Windows shares that connection."
    if "RESULT:Success" in text:
        return True, "Hotspot started." if action == "start" else "Hotspot stopped."
    return False, text or out.stderr.strip() or "Unknown error"

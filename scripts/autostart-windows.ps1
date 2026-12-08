# Registra il bot come attivita' pianificata di Windows: parte all'accesso dell'utente,
# senza finestra, e si riavvia da solo se si chiude per errore.
#   Installa:  powershell -ExecutionPolicy Bypass -File scripts\autostart-windows.ps1
#   Rimuovi:   powershell -ExecutionPolicy Bypass -File scripts\autostart-windows.ps1 -Remove
# Non servono diritti di amministratore. Ollama per Windows si avvia gia' da solo all'accesso.
param([switch]$Remove)

$TaskName = "LeonidaBot"
$Root = Split-Path -Parent $PSScriptRoot

if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Host "Attivita' $TaskName rimossa."
    exit 0
}

$Pythonw = Join-Path $Root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $Pythonw)) { throw "Non trovo ${Pythonw}: crea prima il venv (vedi README)." }
if (-not (Test-Path (Join-Path $Root ".env"))) { throw "Manca il file .env in $Root." }
if (-not (Select-String -Path (Join-Path $Root ".env") -Pattern '^LOG_FILE=.+' -Quiet)) {
    Write-Warning "Imposta LOG_FILE=logs/bot.log nel .env: senza finestra e' l'unico modo di vedere gli errori."
}

$action = New-ScheduledTaskAction -Execute $Pythonw -Argument "bot.py" -WorkingDirectory $Root
# 30 secondi di ritardo: lascia il tempo alla rete e a Ollama di partire
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$trigger.Delay = "PT30S"
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
    -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Description "Bot Telegram Leonida (leonida-bot)" -Force | Out-Null
Write-Host "Attivita' $TaskName registrata. Avviala ora con: Start-ScheduledTask -TaskName $TaskName"

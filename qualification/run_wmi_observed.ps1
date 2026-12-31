$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
$q = Join-Path $root 'qualification'
$log = Join-Path $q 'wmi_process_events.jsonl'
$markers = Join-Path $q 'wmi_case_markers.jsonl'
$stdout = Join-Path $q 'wmi_runner_stdout.txt'
$stderr = Join-Path $q 'wmi_runner_stderr.txt'
Remove-Item -LiteralPath $log,$markers,$stdout,$stderr -Force -ErrorAction SilentlyContinue
$env:LOT10_WMI_LOG = $log
$env:LOT10_PROCESS_MARKERS = $markers
$query = "SELECT * FROM __InstanceCreationEvent WITHIN 0.05 WHERE TargetInstance ISA 'Win32_Process'"
$subscriber = Register-WmiEvent -Query $query -SourceIdentifier 'LOT10ConvergedProcessObserver' -Action {
    $p = $Event.SourceEventArgs.NewEvent.TargetInstance
    $raw = [string]$Event.SourceEventArgs.NewEvent.TIME_CREATED
    $record = [pscustomobject]@{
        observed_utc = [DateTime]::UtcNow.ToString('o')
        event_time_created = $raw
        process_id = [int]$p.ProcessId
        parent_process_id = [int]$p.ParentProcessId
        name = [string]$p.Name
        command_line = [string]$p.CommandLine
    }
    $line = $record | ConvertTo-Json -Compress
    [System.IO.File]::AppendAllText($env:LOT10_WMI_LOG, $line + [Environment]::NewLine, [System.Text.UTF8Encoding]::new($false))
}
Start-Sleep -Milliseconds 500
$coverage_before = [DateTime]::UtcNow.ToString('o')
$py = (Get-Command python).Source
$p = Start-Process -FilePath $py -ArgumentList @('-B',(Join-Path $q 'run_def06_wmi_stages.py')) -WorkingDirectory $root -NoNewWindow -PassThru -Wait -RedirectStandardOutput $stdout -RedirectStandardError $stderr
$coverage_after = [DateTime]::UtcNow.ToString('o')
Start-Sleep -Milliseconds 1200
Unregister-Event -SourceIdentifier 'LOT10ConvergedProcessObserver' -ErrorAction SilentlyContinue
Get-Job | Where-Object Name -eq 'LOT10ConvergedProcessObserver' | Remove-Job -Force -ErrorAction SilentlyContinue
$events = @()
if (Test-Path -LiteralPath $log) { $events = @(Get-Content -LiteralPath $log | ForEach-Object { $_ | ConvertFrom-Json }) }
$execEvents = @($events | Where-Object { $_.command_line -match 'mission-execute' })
$positiveBefore = @($execEvents | Where-Object { $_.command_line -match 'M-INTENTIONAL-MUTATION-NONEXISTENT' }).Count -ge 1
$positiveAfter = @($execEvents | Where-Object { $_.command_line -match 'M-INTENTIONAL-MUTATION-NONEXISTENT' }).Count -ge 2
$valid = @($execEvents | Where-Object { $_.command_line -match 'M-DEF06R-OK' }).Count -eq 1
$receipt = @($execEvents | Where-Object { $_.command_line -match 'M-A0-AUTH' }).Count -eq 1
$proof = [pscustomobject]@{
    schema = 'lot10/wmi-independent-process-observation/1'
    observer = 'Windows WMI __InstanceCreationEvent WITHIN 0.05 / Win32_Process'
    observer_independent_of = @('LOT10 engine counters','InvocationWitness','bridge spy')
    subscription_registered = ($null -ne $subscriber)
    coverage_before_utc = $coverage_before
    coverage_after_utc = $coverage_after
    runner_pid = $p.Id
    runner_exit_code = $p.ExitCode
    wmi_event_count = $events.Count
    mission_execute_event_count = $execEvents.Count
    positive_witness_before_detected = $positiveBefore
    positive_witness_after_detected = $positiveAfter
    allowed_def06r_execution_detected_once = $valid
    receipt_absent_initial_execution_detected_once = $receipt
    mission_execute_events = $execEvents
    raw_event_file = $log
    case_marker_file = $markers
    stdout_file = $stdout
    stderr_file = $stderr
    process_exit_codes_source = 'Start-Process returned process ExitCode, separately from WMI start events'
    all_checks_passed = ($p.ExitCode -eq 0 -and $positiveBefore -and $positiveAfter -and $valid -and $receipt)
}
$proof | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $q 'wmi_observation_proof.json') -Encoding utf8
$proof | ConvertTo-Json -Depth 5
if (-not $proof.all_checks_passed) { exit 2 }

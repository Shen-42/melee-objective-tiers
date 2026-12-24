# Asks Windows not to sleep while this process lives. Changes no settings. Exits by itself after $Minutes.
param([int]$Minutes = 130)
$k = Add-Type -Name P -Namespace W -PassThru -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
$r = $k::SetThreadExecutionState([uint32]"0x80000001")
"keep-awake request result: $r (0 would mean failure)"
$end = (Get-Date).AddMinutes($Minutes)
while ((Get-Date) -lt $end) { Start-Sleep 5; $null = $k::SetThreadExecutionState([uint32]"0x80000001") }

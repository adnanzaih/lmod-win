function module {
    $result = & "$PSScriptRoot\python.exe" -B -I "$PSScriptRoot\engine.py" @args
    $status = $LASTEXITCODE
    $reply = $result | ConvertFrom-Json -ErrorAction Stop
    if ($status -ne 0 -or !$reply) { throw "Lmod failed. $($reply.error)" }
    foreach ($item in $reply.changes.PSObject.Properties) {
        [Environment]::SetEnvironmentVariable($item.Name, $item.Value, 'Process')
    }
    if ($reply.message) { $reply.message.TrimEnd() }
}
function ml {
    if (!$args.Count) { module list }
    elseif ($args[0] -match '^(av|avail|list|load|unload|swap|help|show|use|unuse|spider|purge|restore|save|keyword|whatis|reset|overview|refresh|update|savelist|describe|is-loaded|is-avail)$') { module @args }
    else { module load @args }
}
Export-ModuleMember -Function module,ml

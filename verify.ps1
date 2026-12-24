param([Parameter(Mandatory)][string]$Folder)
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $Folder 'Lmod.psm1') -Force
$before = $env:PATH
module -t avail
module load demo legacy
if ($env:DEMO -ne 'yes' -or $env:LEGACY -ne 'enabled') { throw 'Module load failed' }
lmod-demo
module list
module unload legacy
module purge
if ($env:DEMO -or $env:LEGACY -or $env:PATH -cne $before) { throw 'Purge failed' }
'Packaged PowerShell checks passed'

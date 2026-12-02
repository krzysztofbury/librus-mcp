# Prints the root of a new ReFS volume on a dynamic VHDX, such as E:\.
param(
    [Parameter(Mandatory)][string]$Path,
    [string]$Size = '8GB'
)
$ErrorActionPreference = 'Stop'
$partition = New-VHD -Path $Path -SizeBytes $Size -Dynamic |
    Mount-VHD -Passthru |
    Initialize-Disk -PassThru |
    New-Partition -AssignDriveLetter -UseMaximumSize
# Why: client Windows formats ReFS only as a Dev Drive, available from build 22621.
if ([Environment]::OSVersion.Version.Build -ge 22621) {
    $partition | Format-Volume -DevDrive -Confirm:$false -Force | Out-Null
} else {
    $partition | Format-Volume -FileSystem ReFS -Confirm:$false -Force | Out-Null
}
Write-Output "$($partition.DriveLetter):\"

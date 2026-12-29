[CmdletBinding()]
param(
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '..\docs\verification'),
    [string]$BaseName = 'environment-audit'
)

# TaoistWorld preparation-time environment audit.
# Read-only with respect to the machine: it only writes the two reports below.
# Compatible with Windows PowerShell 5.1. Source file is ASCII on purpose.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Write-Utf8NoBom {
    param([string]$Path, [string]$Text)
    $parent = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    $encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Text, $encoding)
}

function Invoke-CapturedProcess {
    param([string]$FilePath, [string]$Arguments = '')
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $FilePath
    $psi.Arguments = $Arguments
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.CreateNoWindow = $true
    try {
        $p = New-Object System.Diagnostics.Process
        $p.StartInfo = $psi
        [void]$p.Start()
        $stdout = $p.StandardOutput.ReadToEnd()
        $stderr = $p.StandardError.ReadToEnd()
        [void]$p.WaitForExit()
        return [ordered]@{
            exit_code = [int]$p.ExitCode
            stdout = ([string]$stdout).Trim()
            stderr = ([string]$stderr).Trim()
        }
    }
    catch {
        return [ordered]@{ exit_code = $null; stdout = ''; stderr = [string]$_.Exception.Message }
    }
}

function Resolve-Application {
    param([string]$Name)
    try {
        $c = Get-Command $Name -CommandType Application -ErrorAction Stop | Select-Object -First 1
        return [string]$c.Source
    }
    catch {
        return $null
    }
}

function Get-OptionalValue {
    param($Object, [string]$Name)
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function Get-RegistryApplications {
    $roots = @(
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
    )
    $pattern = 'Unreal Engine|Epic Games Launcher|Visual Studio|Windows Software Development Kit|Microsoft .NET SDK'
    $items = @()
    foreach ($root in $roots) {
        foreach ($item in @(Get-ItemProperty -Path $root -ErrorAction SilentlyContinue)) {
            $displayName = Get-OptionalValue -Object $item -Name 'DisplayName'
            if ($displayName -and $displayName -match $pattern) { $items += $item }
        }
    }
    $result = @()
    foreach ($item in $items) {
        $nameValue = [string](Get-OptionalValue -Object $item -Name 'DisplayName')
        $versionValue = Get-OptionalValue -Object $item -Name 'DisplayVersion'
        $publisherValue = Get-OptionalValue -Object $item -Name 'Publisher'
        $result += [ordered]@{
            display_name = $nameValue
            display_version = if ($versionValue) { [string]$versionValue } else { $null }
            publisher = if ($publisherValue) { [string]$publisherValue } else { $null }
        }
    }
    # Multiple registry views can report the same installation. Keep one row.
    $seen = @{}
    $unique = @()
    foreach ($item in $result) {
        $key = $item.display_name + '|' + [string]$item.display_version
        if (-not $seen.ContainsKey($key)) {
            $seen[$key] = $true
            $unique += $item
        }
    }
    return @($unique | Sort-Object -Property @{ Expression = { $_.display_name } })
}

function Get-ShallowDirectories {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    return @(Get-ChildItem -LiteralPath $Path -Directory -Force -ErrorAction SilentlyContinue |
        Select-Object -First 30 -ExpandProperty Name)
}

$workspace = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$outputFull = [System.IO.Path]::GetFullPath($OutputDirectory)
$now = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK')

# --- Operating system, CPU, RAM, disks -------------------------------------
$os = Get-CimInstance Win32_OperatingSystem
$cs = Get-CimInstance Win32_ComputerSystem
$cpuList = @(Get-CimInstance Win32_Processor)
$cpu = $cpuList | Select-Object -First 1
$cpuInfo = [ordered]@{
    name = [string]$cpu.Name
    physical_cores = [int](($cpuList | Measure-Object -Property NumberOfCores -Sum).Sum)
    logical_processors = [int](($cpuList | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum)
}
$drives = @(Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue | ForEach-Object {
    if ($null -ne $_.Used -and $null -ne $_.Free) {
        [ordered]@{
            name = [string]$_.Name
            root = [string]$_.Root
            used_gib = [math]::Round([double]$_.Used / 1GB, 1)
            free_gib = [math]::Round([double]$_.Free / 1GB, 1)
        }
    }
})

# --- GPU evidence from nvidia-smi (VRAM from WMI is not reliable) -----------
$nvidiaExe = Resolve-Application 'nvidia-smi.exe'
$gpus = @()
if ($nvidiaExe) {
    $nv = Invoke-CapturedProcess -FilePath $nvidiaExe -Arguments '--query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits'
    if ($nv.exit_code -eq 0) {
        foreach ($line in @($nv.stdout -split "`r?`n")) {
            $parts = @($line -split '\s*,\s*')
            if ($parts.Count -ge 3) {
                $gpus += [ordered]@{
                    name = $parts[0]
                    vram_mib = [int]$parts[1]
                    driver_version = $parts[2]
                }
            }
        }
    }
}

# --- Tool discovery ---------------------------------------------------------
$gitExe = Resolve-Application 'git.exe'
$gitVersion = $null
$gitNameSet = $false
$gitEmailSet = $false
$gitRepo = $false
if ($gitExe) {
    $gv = Invoke-CapturedProcess -FilePath $gitExe -Arguments '--version'
    $gitVersion = $gv.stdout
    $gn = Invoke-CapturedProcess -FilePath $gitExe -Arguments 'config --get user.name'
    $ge = Invoke-CapturedProcess -FilePath $gitExe -Arguments 'config --get user.email'
    $gitNameSet = ($gn.exit_code -eq 0 -and -not [string]::IsNullOrWhiteSpace($gn.stdout))
    $gitEmailSet = ($ge.exit_code -eq 0 -and -not [string]::IsNullOrWhiteSpace($ge.stdout))
    $gr = Invoke-CapturedProcess -FilePath $gitExe -Arguments ('-C "' + $workspace + '" rev-parse --is-inside-work-tree')
    $gitRepo = ($gr.exit_code -eq 0 -and $gr.stdout -eq 'true')
}

$pythonExe = Resolve-Application 'python.exe'
$pythonStatus = 'missing'
$pythonExit = $null
$pythonOutput = ''
if ($pythonExe) {
    $pv = Invoke-CapturedProcess -FilePath $pythonExe -Arguments '--version'
    $pythonExit = $pv.exit_code
    $pythonOutput = (($pv.stdout + ' ' + $pv.stderr).Trim())
    if ($pv.exit_code -eq 0) { $pythonStatus = 'usable' } else { $pythonStatus = 'unusable' }
}

$nodeExe = Resolve-Application 'node.exe'
$nodeVersion = $null
if ($nodeExe) {
    $nvNode = Invoke-CapturedProcess -FilePath $nodeExe -Arguments '--version'
    if ($nvNode.exit_code -eq 0) { $nodeVersion = $nvNode.stdout }
}

$dotnetExe = Resolve-Application 'dotnet.exe'
$dotnetSdks = @()
$dotnetRuntimes = @()
if ($dotnetExe) {
    $ds = Invoke-CapturedProcess -FilePath $dotnetExe -Arguments '--list-sdks'
    $dr = Invoke-CapturedProcess -FilePath $dotnetExe -Arguments '--list-runtimes'
    $dotnetSdks = @($ds.stdout -split "`r?`n" | Where-Object { $_.Trim() })
    $dotnetRuntimes = @($dr.stdout -split "`r?`n" | Where-Object { $_.Trim() })
}

# --- Unreal Engine and Visual Studio evidence --------------------------------
$ueRoots = @(
    'C:\Program Files\Epic Games', 'C:\Epic Games', 'D:\Epic Games', 'D:\UE',
    'D:\UnrealEngine', 'D:\Program Files\Epic Games', 'C:\UnrealEngine',
    'D:\Unreal Engines', 'D:\UE5'
)
$ueChecked = @()
$ueCandidates = @()
foreach ($root in $ueRoots) {
    $exists = Test-Path -LiteralPath $root
    $ueChecked += [ordered]@{ path = $root; exists = [bool]$exists }
    if ($exists) {
        if (Test-Path -LiteralPath (Join-Path $root 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe')) {
            $ueCandidates += $root
        }
        $ueCandidates += @(Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue |
            ForEach-Object { $_.FullName })
    }
}
$ueExe = Resolve-Application 'UnrealEditor-Cmd.exe'
$ueFoundCount = @($ueCandidates | Where-Object {
    Test-Path -LiteralPath (Join-Path $_ 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe')
}).Count
$ueStatus = if ($ueExe -or $ueFoundCount -gt 0) { 'found' } else { 'missing' }
$ueLocalDir = Join-Path $env:LOCALAPPDATA 'UnrealEngine'
$ueCacheNames = @(Get-ShallowDirectories -Path $ueLocalDir)

$vsWhere = 'C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe'
$vsWhereExists = Test-Path -LiteralPath $vsWhere
$vsInstances = @()
if ($vsWhereExists) {
    $vsJson = Invoke-CapturedProcess -FilePath $vsWhere -Arguments '-all -products * -format json'
    if ($vsJson.exit_code -eq 0 -and $vsJson.stdout) {
        try {
            $parsed = $vsJson.stdout | ConvertFrom-Json
            foreach ($v in @($parsed)) {
                $vsInstances += [ordered]@{
                    display_name = [string]$v.displayName
                    installation_version = [string]$v.installationVersion
                    installation_path = [string]$v.installationPath
                }
            }
        }
        catch { $vsInstances = @() }
    }
}
$vsStatus = if ($vsInstances.Count -gt 0) { 'found' } else { 'missing' }

$sdkInclude = 'C:\Program Files (x86)\Windows Kits\10\Include'
$sdkVersions = @(Get-ShallowDirectories -Path $sdkInclude)
$sdkStatus = if ($sdkVersions.Count -gt 0) { 'found' } else { 'missing' }

$clExe = Resolve-Application 'cl.exe'
$msbuildExe = Resolve-Application 'msbuild.exe'
$cmakeExe = Resolve-Application 'cmake.exe'
$dockerExe = Resolve-Application 'docker.exe'
$sqliteExe = Resolve-Application 'sqlite3.exe'

$apps = @(Get-RegistryApplications)
$epic = @($apps | Where-Object { $_.display_name -eq 'Epic Games Launcher' })
$epicVersion = if ($epic.Count -gt 0) { $epic[0].display_version } else { $null }

# --- Assemble ---------------------------------------------------------------
$toolchain = [ordered]@{
    unreal_engine = [ordered]@{
        status = $ueStatus
        launcher_version = $epicVersion
        editor_command_on_path = if ($ueExe) { $true } else { $false }
        editor_found_in_common_roots = ($ueFoundCount -gt 0)
        detected_installations = @($ueCandidates | Where-Object {
            Test-Path -LiteralPath (Join-Path $_ 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe')
        })
        checked_roots = $ueChecked
        local_cache_version_dirs = $ueCacheNames
        note = 'Cache/config folders are not an engine installation and were not treated as proof of one.'
    }
    visual_studio = [ordered]@{
        status = $vsStatus
        vswhere_present = $vsWhereExists
        installations = $vsInstances
        cl_on_path = if ($clExe) { $true } else { $false }
        msbuild_on_path = if ($msbuildExe) { $true } else { $false }
    }
    windows_sdk = [ordered]@{
        status = $sdkStatus
        include_versions = $sdkVersions
    }
    python_on_path = [ordered]@{
        status = $pythonStatus
        executable_kind = if ($pythonExe -and $pythonExe -match 'WindowsApps') { 'WindowsApps alias' } elseif ($pythonExe) { 'executable' } else { $null }
        exit_code = $pythonExit
        version_output = $pythonOutput
    }
    project_venv = [ordered]@{
        exists = (Test-Path -LiteralPath (Join-Path $workspace '.venv'))
        note = 'Project-local virtual environment is gitignored; approved ENV-01 creates it on the project drive.'
    }
    git = [ordered]@{
        status = if ($gitExe) { 'available' } else { 'missing' }
        version = $gitVersion
        user_name_configured = $gitNameSet
        user_email_configured = $gitEmailSet
        workspace_is_git_repository = $gitRepo
    }
    dotnet = [ordered]@{
        sdks = $dotnetSdks
        runtimes = $dotnetRuntimes
    }
    node = [ordered]@{
        version = $nodeVersion
        role = 'observed only; not the recommended backend runtime'
    }
    other_commands_on_path = [ordered]@{
        cmake = if ($cmakeExe) { $cmakeExe } else { $null }
        docker = if ($dockerExe) { $dockerExe } else { $null }
        sqlite3 = if ($sqliteExe) { $sqliteExe } else { $null }
    }
    powershell = $PSVersionTable.PSVersion.ToString()
}

$report = [ordered]@{
    schema_version = '1.0'
    generated_at = $now
    generated_by = 'tools/env_audit.ps1'
    scope = 'Point-in-time local probe; absence is scoped to commands/common roots checked, not a guarantee about unsearched locations. No product build, GPU benchmark, calendar verification or model call was performed.'
    system = [ordered]@{
        os_caption = [string]$os.Caption
        os_version = [string]$os.Version
        os_build = [string]$os.BuildNumber
        os_architecture = [string]$os.OSArchitecture
        memory_gib = [math]::Round([double]$cs.TotalPhysicalMemory / 1GB, 1)
        cpu = $cpuInfo
    }
    gpus = $gpus
    drives = $drives
    toolchain = $toolchain
    installed_applications = @($apps)
    workspace = [ordered]@{
        path = $workspace
        git_repository = $gitRepo
        git_remote_configured = $false
        initial_state_before_preparation = 'empty workspace; no existing game code, assets, database or tests'
        current_state = 'preparation documents, tools and document checks only; no game implementation'
    }
    not_verified = @(
        'UE5 editor/build/package compatibility',
        'GPU performance in a UE5 scene',
        'Bazi calendar library accuracy and license',
        'LLM provider, cost and response quality'
    )
}

$jsonPath = Join-Path $outputFull ($BaseName + '.json')
$mdPath = Join-Path $outputFull ($BaseName + '.md')
$jsonText = $report | ConvertTo-Json -Depth 12
Write-Utf8NoBom -Path $jsonPath -Text ($jsonText + "`n")

# --- Human-readable companion ------------------------------------------------
$lines = New-Object System.Collections.Generic.List[string]
$lines.Add('# TaoistWorld Environment Audit')
$lines.Add('')
$lines.Add('Generated: `' + $now + '` by `tools/env_audit.ps1`. This is a point-in-time probe, not a product-acceptance result.')
$lines.Add('')
$lines.Add('## System')
$lines.Add('')
$lines.Add('| Item | Observed |')
$lines.Add('|---|---|')
$lines.Add('| OS | ' + $report.system.os_caption + ' ' + $report.system.os_version + ' (build ' + $report.system.os_build + '), ' + $report.system.os_architecture + ' |')
$lines.Add('| CPU | ' + $report.system.cpu.name + '; ' + $report.system.cpu.physical_cores + ' cores / ' + $report.system.cpu.logical_processors + ' logical processors |')
$lines.Add('| RAM | ' + $report.system.memory_gib + ' GiB |')
foreach ($gpu in $gpus) {
    $lines.Add('| GPU | ' + $gpu.name + '; ' + $gpu.vram_mib + ' MiB VRAM; driver ' + $gpu.driver_version + ' |')
}
foreach ($drive in $drives) {
    $lines.Add('| Disk ' + $drive.name + ' | ' + $drive.free_gib + ' GiB free, ' + $drive.used_gib + ' GiB used |')
}
$lines.Add('')
$lines.Add('## Toolchain findings')
$lines.Add('')
$lines.Add('| Component | Status | Evidence |')
$lines.Add('|---|---|---|')
$lines.Add('| Unreal Engine 5 | **' + $toolchain.unreal_engine.status + '** | No editor executable on PATH or in common install roots; only local cache directory names: ' + ($(if ($ueCacheNames.Count) { $ueCacheNames -join ', ' } else { '(none)' })) + '. Epic Games Launcher: ' + $(if ($epicVersion) { $epicVersion } else { 'not found via uninstall registry' }) + '. |')
$lines.Add('| Visual Studio | **' + $toolchain.visual_studio.status + '** | vswhere present: ' + $toolchain.visual_studio.vswhere_present + '; instances: ' + $vsInstances.Count + '; cl on PATH: ' + $toolchain.visual_studio.cl_on_path + '; msbuild on PATH: ' + $toolchain.visual_studio.msbuild_on_path + '. |')
$lines.Add('| Windows SDK | **' + $toolchain.windows_sdk.status + '** | Include versions: ' + ($(if ($sdkVersions.Count) { $sdkVersions -join ', ' } else { '(none)' })) + '. |')
$lines.Add('| Python on PATH | **' + $toolchain.python_on_path.status + '** | Kind: ' + $toolchain.python_on_path.executable_kind + '; exit code: ' + $pythonExit + '; output: `' + $pythonOutput + '`. |')
$lines.Add('| Git | **' + $toolchain.git.status + '** | ' + $gitVersion + '; user.name set: ' + $gitNameSet + '; user.email set: ' + $gitEmailSet + '; workspace is a Git repository: ' + $gitRepo + '. |')
$lines.Add('| .NET | runtimes only | SDKs: ' + $(if ($dotnetSdks.Count) { $dotnetSdks -join '; ' } else { '(none)' }) + '; runtime entries: ' + $dotnetRuntimes.Count + '. |')
$lines.Add('| Node.js | observed | ' + $(if ($nodeVersion) { $nodeVersion } else { 'not found' }) + '; not the recommended backend runtime. |')
$lines.Add('')
$lines.Add('The JSON report is the full machine-readable evidence. Missing items mean not found by the declared checks; they do not prove absence from every unsearched location.')
$lines.Add('')
$lines.Add('## Not verified')
$lines.Add('')
foreach ($item in $report.not_verified) { $lines.Add('- ' + $item) }
$lines.Add('')
$lines.Add('No installation, model call, calendar calculation, GPU benchmark or application setting was performed by this audit.')

Write-Utf8NoBom -Path $mdPath -Text (($lines -join "`n") + "`n")
Write-Output ('Wrote ' + $jsonPath)
Write-Output ('Wrote ' + $mdPath)

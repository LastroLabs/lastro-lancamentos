# Runs the proof inside the Lastro Docker Compose dev image.
param([switch]$MigrationsOnly, [switch]$TestsOnly)

$ErrorActionPreference = 'Stop'
if ($MigrationsOnly -and $TestsOnly) {
    throw 'Escolha -MigrationsOnly ou -TestsOnly.'
}

function Confirm-DockerEngine {
    $dockerExe = (Get-Command docker.exe -CommandType Application -ErrorAction Stop).Source
    $startInfo = [Diagnostics.ProcessStartInfo]::new($dockerExe, 'version --format "{{.Server.Version}}"')
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $process = [Diagnostics.Process]::Start($startInfo)
    try {
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        if (-not $process.WaitForExit(15000)) {
            if (-not $process.HasExited) { $process.Kill() }
            throw 'O Docker não respondeu em 15 segundos. Confira o estado do engine no Docker Desktop.'
        }
        if ($process.ExitCode -ne 0) {
            $detail = $stderr.GetAwaiter().GetResult().Trim()
            throw "Falha na checagem do Docker. $detail"
        }
        Write-Host "Docker disponível ($($stdout.GetAwaiter().GetResult().Trim()))."
    }
    finally {
        $process.Dispose()
    }
}

function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command retornou código $LASTEXITCODE." }
}

function Invoke-Postgres {
    param([string]$Container, [string]$Database, [string]$Sql)
    $Sql | docker exec -i $Container psql -X -qAt -v ON_ERROR_STOP=1 -U postgres -d $Database
    if ($LASTEXITCODE -ne 0) { throw "psql falhou em $Database (código $LASTEXITCODE)." }
}

function Invoke-Migration {
    param([string]$Database, [string]$Revision)
    $server = "$($container):5432/$Database"
    $migrationsUrl = "postgresql+psycopg://lastro_owner:$dbCredential@$server"
    $appUrl = "postgresql+psycopg://lastro_app:$dbCredential@$server"
    Write-Output "Alembic: $Database, upgrade $Revision"
    Invoke-ProofCommand docker ($compose + @(
        'run', '--rm', '-T', '-e', "MIGRATIONS_DATABASE_URL=$migrationsUrl",
        '-e', "DATABASE_URL=$appUrl", 'dev', 'python', '-m', 'alembic', 'upgrade', $Revision
    ))
    if ($LASTEXITCODE -ne 0) { throw "Alembic falhou em $Database (código $LASTEXITCODE)." }
}

function Invoke-ProofCommand {
    param([string]$Command, [string[]]$Arguments)
    # Windows PowerShell represents native stderr as ErrorRecord when redirected.
    $ErrorActionPreference = 'Continue'
    & $Command @Arguments 2>&1 | ForEach-Object { $_.ToString() }
}

function Test-Migrations {
    param([int]$Major)
    $container = "lastro-196-pg$Major-$runId"
    $image = "postgres:$Major"
    $dbCredential = [guid]::NewGuid().ToString('N')
    $started = $false

    try {
        $null = Invoke-Checked docker @(
            'run', '-d', '--rm', '--name', $container, '--network', "$($project)_default",
            '-e', "POSTGRES_PASSWORD=$dbCredential", $image
        )
        $started = $true
        $ready = $false
        for ($attempt = 0; $attempt -lt 60 -and -not $ready; $attempt++) {
            docker exec $container pg_isready -q -h 127.0.0.1 -U postgres
            $ready = $LASTEXITCODE -eq 0
            if (-not $ready) { Start-Sleep -Seconds 1 }
        }
        if (-not $ready) { throw "PostgreSQL $Major não iniciou em 60 segundos." }

        Invoke-Checked docker @('image', 'inspect', '--format', '{{json .RepoDigests}}', $image)
        $version = Invoke-Postgres $container postgres 'SHOW server_version_num'
        if ([math]::Floor([int]$version / 10000) -ne $Major) {
            throw "Versão inesperada no PostgreSQL $Major ($version)."
        }
        Invoke-Postgres $container postgres 'SHOW server_version'
        Invoke-Postgres $container postgres (Get-Content -Raw 'migrations/bootstrap/create_roles.sql')
        Invoke-Postgres $container postgres @"
ALTER ROLE lastro_owner WITH PASSWORD '$dbCredential';
ALTER ROLE lastro_app WITH PASSWORD '$dbCredential';
CREATE DATABASE lastro_clean OWNER lastro_owner;
CREATE DATABASE lastro_upgrade OWNER lastro_owner;
"@
        Invoke-Migration lastro_clean head
        Invoke-Migration lastro_upgrade 0009
        $before = Invoke-Postgres $container lastro_upgrade 'SELECT version_num FROM alembic_version'
        if ($before -ne '0009') { throw "Revisão de partida inesperada ($before)." }
        Invoke-Postgres $container lastro_upgrade "INSERT INTO escritorio (nome) VALUES ('Escritorio sintetico 196')"
        Invoke-Migration lastro_upgrade head
        Invoke-Migration lastro_upgrade head

        foreach ($db in @('lastro_clean', 'lastro_upgrade')) {
            $head = Invoke-Postgres $container $db 'SELECT version_num FROM alembic_version'
            if ($head -ne $expectedHead) { throw "Revisão inesperada em $db ($head)." }
            Write-Output "$db em $head"
            Invoke-Postgres $container $db 'SELECT extname, extversion FROM pg_extension ORDER BY extname'
        }
        $preserved = Invoke-Postgres $container lastro_upgrade "SELECT count(*) FROM escritorio WHERE nome = 'Escritorio sintetico 196'"
        if ($preserved -ne '1') { throw 'O registro sintético não foi preservado.' }
    }
    finally {
        if ($started) { docker rm -f $container | Out-Null }
    }
}

$repo = Split-Path -Parent $PSScriptRoot
$runId = [guid]::NewGuid().ToString('N').Substring(0, 8)
$project = "lastro196$runId"
$results = Join-Path ([IO.Path]::GetTempPath()) "lastro-196-evidence-$runId"
$composeEnv = Join-Path $results 'compose.env'
$compose = @('compose', '--project-name', $project, '--env-file', $composeEnv, '--profile', 'dev')
$projectStarted = $false
Push-Location $repo
try {
    Write-Host 'Verificando se o engine do Docker responde...'
    Confirm-DockerEngine
    New-Item -Path $results -ItemType Directory | Out-Null
    Write-Output "Evidências em $results"
    Invoke-Checked git @('rev-parse', 'HEAD') | Tee-Object (Join-Path $results 'sha.txt')
    @(
        'DATABASE_URL=', 'MIGRATIONS_DATABASE_URL=', 'POSTGRES_PASSWORD=',
        'OWNER_DB_PASSWORD=', 'APP_DB_PASSWORD='
    ) | Set-Content -Encoding ascii $composeEnv
    Write-Host 'Preparando a imagem dev do Lastro...'
    Invoke-Checked docker ($compose + @('build', 'dev'))
    $projectStarted = $true
    Invoke-Checked docker ($compose + @('up', '-d', 'docker-proxy'))
    if (-not $TestsOnly) {
        $headOutput = Invoke-Checked docker ($compose + @(
            'run', '--rm', '-T', 'dev', 'python', '-m', 'alembic', 'heads'
        ))
        if (@($headOutput).Count -ne 1 -or $headOutput -notmatch '^(\S+) \(head\)$') {
            throw 'O Alembic precisa ter uma única revisão de ponta.'
        }
        $expectedHead = $Matches[1]
    }

    if (-not $MigrationsOnly) {
        @'
import sys


def pytest_sessionstart(session):
    sys.modules["_lastro_core_fixtures"].POSTGRES_IMAGE = "postgres:17"
'@ | Set-Content -Encoding ascii (Join-Path $results 'lastro_pg17_probe.py')
    }

    $migrationFailures = @()
    $suiteExitCodes = @{}
    foreach ($major in @(18, 17)) {
        if (-not $TestsOnly) {
            Write-Host "Verificando migrações no PostgreSQL $major..."
            $migrationLog = Join-Path $results "pg$major-migrations.txt"
            try {
                Test-Migrations $major | Tee-Object $migrationLog
            }
            catch {
                $_.Exception.Message | Tee-Object -Append $migrationLog
                $migrationFailures += $major
            }
        }

        if ($MigrationsOnly) { continue }

        Write-Host "Rodando o pytest no PostgreSQL $major..."
        $pytestArgs = $compose + @(
            'run', '--rm', '-T', '--volume', "$($results):/lastro-evidence",
            '-e', 'PYTHONPATH=/app/src:/lastro-evidence', 'dev', 'pytest', '-q'
        )
        if ($major -eq 17) { $pytestArgs += @('-p', 'lastro_pg17_probe') }
        $pytestArgs += "--junitxml=/lastro-evidence/pg$major-pytest.xml"
        $suiteLog = Join-Path $results "pg$major-pytest.txt"
        Invoke-ProofCommand docker $pytestArgs | Tee-Object $suiteLog
        $suiteExitCodes[$major] = $LASTEXITCODE
        "pytest PostgreSQL $major = $($suiteExitCodes[$major])" |
            Add-Content -Encoding utf8 (Join-Path $results 'pytest-exit-codes.txt')
    }

    if ($migrationFailures.Count -or $suiteExitCodes[18] -or $suiteExitCodes[17]) {
        throw "A prova teve falhas ou divergências. Conferir as evidências em $results."
    }
    if ($MigrationsOnly) { Write-Output 'Migrações verificadas em PostgreSQL 18 e 17.' }
}
finally {
    if ($projectStarted) { docker @compose down --volumes }
    Pop-Location
}

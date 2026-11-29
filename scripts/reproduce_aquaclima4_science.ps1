param(
    [string]$History = 'data/aquaclima-2/cycle04/recovered-history-30',
    [string]$Output = 'data/aquaclima-2/cycle04',
    [switch]$ExportLab
)

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $env:UV_CACHE_DIR = (Join-Path (Get-Location) '.uv-cache')
    $env:UV_PYTHON_DOWNLOADS = 'never'
    $env:OMP_NUM_THREADS = '2'
    $env:OPENBLAS_NUM_THREADS = '2'
    $scientificPython = '.\.venv\Scripts\python.exe'
    $base = 'data/aquaclima-2/consolidated/history-30'
    foreach ($scope in @('development', 'replay')) {
        $replay = @()
        $control = 'validation-before'
        if ($scope -eq 'replay') {
            $replay = @('--replay-2025')
            $control = 'validation-before-replay'
        }
        if (-not (Test-Path -LiteralPath "data/aquaclima-2/cycle04/$control/report.json")) {
            & uv run --offline --no-sync --with scikit-learn==1.7.2 python -m aquaclima.modeling.cycle04_validation --history $base --output "data/aquaclima-2/cycle04/$control" --trees @replay
            if ($LASTEXITCODE -ne 0) { throw 'Falha no contraste de controle' }
        }
        & uv run --offline --no-sync --with scikit-learn==1.7.2 python -m aquaclima.modeling.cycle04_validation --history $History --output "$Output/validation-$scope" --trees @replay
        if ($LASTEXITCODE -ne 0) { throw "Falha na validação $scope" }
    }
    & $scientificPython -m aquaclima.modeling.cycle04_anomalies --history $History --output "$Output/anomalies"
    if ($LASTEXITCODE -ne 0) { throw 'Falha na auditoria de resíduos' }
    & $scientificPython -m aquaclima.modeling.cycle04_transfer --history $History --output "$Output/guadalupe-transfer"
    if ($LASTEXITCODE -ne 0) { throw 'Falha na transferência regional' }
    & $scientificPython scripts/snapshot_aquaclima4_observatory.py --history $History --output "$Output/observatory-snapshot"
    if ($LASTEXITCODE -ne 0) { throw 'Falha na consolidação do observatório' }
    if ($ExportLab) {
        & $scientificPython scripts/export_aquaclima4_lab.py --history $History --results $Output
        if ($LASTEXITCODE -ne 0) { throw 'O contrato científico do laboratório diverge das fontes' }
        & $scientificPython scripts/record_aquaclima4_cycle.py --history $History --results $Output
        if ($LASTEXITCODE -ne 0) { throw 'Falha na preparação de evidências e relatório' }
    }
} finally {
    Pop-Location
}

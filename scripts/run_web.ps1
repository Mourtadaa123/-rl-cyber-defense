$ErrorActionPreference = "Stop"

if (-not $env:OPENBLAS_NUM_THREADS) {
    $env:OPENBLAS_NUM_THREADS = "1"
}

python -m src.web.server --open-browser @args

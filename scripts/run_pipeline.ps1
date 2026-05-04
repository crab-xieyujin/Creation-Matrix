param(
    [Parameter(Mandatory = $true)][string]$Workdir,
    [int]$TopicIndex = 0
)

Set-Location -LiteralPath $Workdir
$env:PYTHONPATH = 'src'
python -m toutiao_pipeline run-rotating --index $TopicIndex

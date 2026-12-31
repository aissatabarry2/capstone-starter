param(
    [string]$BaseUrl = "http://localhost:8080",
    [string]$Prompt = "Explique en deux phrases ce qu'est DevOps.",
    [int]$Count = 20,
    [string]$Out = "bench.csv"
)

$encoded = [uri]::EscapeDataString($Prompt)
$uri = "$BaseUrl/ask?prompt=$encoded"

Write-Host "Requête de chauffe (non comptée)..."
$watch = [Diagnostics.Stopwatch]::StartNew()
$warm = Invoke-RestMethod -Method Post -Uri $uri -TimeoutSec 300
$watch.Stop()
Write-Host ("Chauffe : {0:N1} s (latency_s de l'API : {1})" -f $watch.Elapsed.TotalSeconds, $warm.latency_s)

$rows = foreach ($i in 1..$Count) {
    $r = Invoke-RestMethod -Method Post -Uri $uri -TimeoutSec 300
    [pscustomobject]@{
        i            = $i
        latency_s    = [double]$r.latency_s
        tokens_in    = [int]$r.tokens_in
        tokens_out   = [int]$r.tokens_out
        tokens_per_s = $r.tokens_per_s
    }
}
$rows | Export-Csv -NoTypeInformation -Encoding utf8 $Out

$sorted = @($rows.latency_s | Sort-Object)
$total = $sorted.Count
if ($total % 2 -eq 1) { $median = $sorted[($total - 1) / 2] }
else { $median = ($sorted[$total / 2 - 1] + $sorted[$total / 2]) / 2 }
$p95 = $sorted[[math]::Ceiling(0.95 * $total) - 1]
$avgIn = ($rows | Measure-Object tokens_in -Average).Average
$avgOut = ($rows | Measure-Object tokens_out -Average).Average

"Résultats ({0} requêtes) : médiane = {1:N2} s ; p95 = {2:N2} s ; tokens entrée moyens = {3:N1} ; tokens sortie moyens = {4:N1}" -f $total, $median, $p95, $avgIn, $avgOut
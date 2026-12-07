# Exports the deck to PDF with PowerPoint (Windows). Run from this folder.
$in = Join-Path $PSScriptRoot "PolyAgents_Assignment4_Slides.pptx"
$out = Join-Path $PSScriptRoot "PolyAgents_Assignment4_Slides.pdf"
$pp = New-Object -ComObject PowerPoint.Application
$deck = $pp.Presentations.Open($in, $true, $false, $false)
$deck.SaveAs($out, 32)
$deck.Close()
$pp.Quit()
Write-Output "wrote $out"

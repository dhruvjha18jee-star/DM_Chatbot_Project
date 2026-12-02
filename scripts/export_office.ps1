param(
    [Parameter(Mandatory=$true)][string]$Mode,
    [Parameter(Mandatory=$true)][string]$InputPath,
    [Parameter(Mandatory=$true)][string]$OutputPath
)

$ErrorActionPreference = "Stop"
$inFull = (Resolve-Path $InputPath).Path

if ($Mode -eq "docx2pdf") {
    $outFull = [System.IO.Path]::GetFullPath($OutputPath)
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    try {
        $doc = $word.Documents.Open($inFull, $false, $false)
        # Update Table of Contents and all PAGE/NUMPAGES fields cleanly before saving and exporting.
        foreach ($toc in $doc.TablesOfContents) {
            $toc.Update()
        }
        $doc.Fields.Update() | Out-Null
        foreach ($sec in $doc.Sections) {
            foreach ($ft in $sec.Footers) {
                $ft.Range.Fields.Update() | Out-Null
            }
        }
        $doc.Save()
        # 17 = wdFormatPDF
        $doc.SaveAs([ref]$outFull, [ref]17)
        $doc.Close($false)
        Write-Output "Exported PDF successfully: $outFull"
    } finally {
        $word.Quit()
        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
    }
}
elseif ($Mode -eq "pptx2png") {
    $outDir = [System.IO.Path]::GetFullPath($OutputPath)
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
    $ppt = New-Object -ComObject PowerPoint.Application
    try {
        # Open(FileName, ReadOnly, Untitled, WithWindow)
        $pres = $ppt.Presentations.Open($inFull, $true, $false, $false)
        $pres.SaveAs($outDir, 18) # 18 = ppSaveAsPNG
        $pres.Close()
        Write-Output "Exported slide PNGs successfully to: $outDir"
    } finally {
        $ppt.Quit()
        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($ppt) | Out-Null
    }
}

<#
  Sends one picture to a Windows printer, filling the whole page (borderless if the paper size / driver allows it).
  Used by photobooth/utils/printing.py. Parameters:
    -File     picture to print (the whole sheet, already laid out)
    -Printer  printer name, empty = the default printer
    -Copies   number of copies
    -ToFile   (testing) print to this file instead of paper, for printers like "Microsoft Print to PDF"
#>
param(
    [Parameter(Mandatory = $true)][string]$File,
    [string]$Printer = '',
    [int]$Copies = 1,
    [string]$ToFile = ''
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$doc = New-Object System.Drawing.Printing.PrintDocument
if ($Printer) { $doc.PrinterSettings.PrinterName = $Printer }
if (-not $doc.PrinterSettings.IsValid) { throw "printer not found: '$Printer'" }

$doc.DocumentName = [System.IO.Path]::GetFileName($File)
$doc.PrinterSettings.Copies = [int16]$Copies
$doc.DefaultPageSettings.Landscape = $false
$doc.DefaultPageSettings.Margins = New-Object System.Drawing.Printing.Margins(0, 0, 0, 0)
$doc.OriginAtMargins = $false

# paper: the 10x15 cm (4x6 in) one, if the driver offers it by that name; otherwise the printer's current paper
foreach ($size in $doc.PrinterSettings.PaperSizes) {
    if ($size.PaperName -match '10\s*x\s*15|4\s*x\s*6|\b4R\b|Photo 4') {
        $doc.DefaultPageSettings.PaperSize = $size
        break
    }
}

if ($ToFile) {
    $doc.PrinterSettings.PrintToFile = $true
    $doc.PrinterSettings.PrintFileName = $ToFile
}

$script:image = [System.Drawing.Image]::FromFile($File)
try {
    $doc.add_PrintPage({
            param($sender, $e)
            $bounds = $e.PageBounds
            $rect = New-Object System.Drawing.RectangleF(-$e.PageSettings.HardMarginX, -$e.PageSettings.HardMarginY, $bounds.Width, $bounds.Height)
            $e.Graphics.DrawImage($script:image, $rect)
            $e.HasMorePages = $false
        })
    $doc.Print()
} finally {
    $script:image.Dispose()
}

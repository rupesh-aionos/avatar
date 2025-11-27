$Uri = "http://127.0.0.1:5000/lip-sync"

$videoPath = "Wav2Lip/backend/15aecebe-bc04-49e1-bcde-f21650b68a7d_finalTEMP_MPY_wvf_snd.mp3"
$audioPath = "Wav2Lip/backend/46fdec1d-b5b8-4dc9-824e-ed0fb16f39bc_finalTEMP_MPY_wvf_snd.mp3"
$outputPath = "output_test.mp4"

$form = @{
    video = Get-Item $videoPath
    audio = Get-Item $audioPath
}

$response = Invoke-WebRequest -Uri $Uri -Method Post -Form $form -OutFile $outputPath

Write-Host "Response status code: $($response.StatusCode)"
Write-Host "Output saved to $outputPath"

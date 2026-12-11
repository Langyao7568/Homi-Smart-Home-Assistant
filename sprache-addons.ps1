# Installiert und startet Whisper (Deutsch) und Piper (Deutsch) als HA-Add-ons. Freigegeben am 2026-12-06.
. "$PSScriptRoot\ha-tools.ps1"
$plan = @(
  @{ slug = 'core_whisper'; options = @{ model = 'small-int8'; language = 'de'; beam_size = 1 } },
  @{ slug = 'core_piper'; options = @{ voice = 'de_DE-thorsten-high' } }
)
foreach ($a in $plan) {
  $info = Invoke-Sup "/addons/$($a.slug)/info"
  if (-not $info.version) { "Installiere $($a.slug) ..."; [void](Invoke-Sup "/store/addons/$($a.slug)/install" 'post' $null 1200) }
  $info = Invoke-Sup "/addons/$($a.slug)/info"
  $opts = @{}; $info.options.PSObject.Properties | % { $opts[$_.Name] = $_.Value }; $a.options.GetEnumerator() | % { $opts[$_.Key] = $_.Value }
  [void](Invoke-Sup "/addons/$($a.slug)/options" 'post' @{ options = $opts; boot = 'auto'; watchdog = $true })
  if ($info.state -ne 'started') { "Starte $($a.slug) ..."; [void](Invoke-Sup "/addons/$($a.slug)/start" 'post' $null 600) } else { [void](Invoke-Sup "/addons/$($a.slug)/restart" 'post' $null 600) }
  $info = Invoke-Sup "/addons/$($a.slug)/info"
  "{0}: Version {1}, Zustand {2}, Optionen {3}" -f $a.slug, $info.version, $info.state, ($info.options | ConvertTo-Json -Compress)
}

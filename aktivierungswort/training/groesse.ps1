Get-ChildItem C:\Homi\aktivierungswort | ForEach-Object {
  $s = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
  "{0}  {1:N0} MB" -f $_.Name, ($s/1MB) }

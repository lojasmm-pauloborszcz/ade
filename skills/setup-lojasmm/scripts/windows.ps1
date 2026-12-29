param([string]$Fingerprint='', [ValidateSet('Check','Trust','Site','Shortcut')][string]$Action='Check',
 [ValidatePattern('^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$')][string]$Slug='arcane',
 [ValidateRange(1,65535)][int]$Port=3552,
 [ValidatePattern('^[A-Za-z0-9._-]+$')][string]$Distro='Ubuntu')
$ErrorActionPreference='Stop'
$domain="$Slug.dev.lojasmm.com.br"
if($Action -eq 'Check'){
 wsl.exe -l -v
 Get-PSDrive C
 Get-NetTCPConnection -State Listen -LocalPort 80,443 -ErrorAction SilentlyContinue
 wsl.exe -d $Distro -- systemctl is-active caddy
 return
}
if($Action -eq 'Trust'){
 $id=wsl.exe -d $Distro -u root -- cat /etc/caddy/mm-ca-id
 if($id -notmatch '^mm-[0-9a-f]{12}$'){throw 'CA invalida'}
 $ca="/var/lib/caddy/.local/share/caddy/pki/authorities/$id/root.crt"
 $data=wsl.exe -d $Distro -u root -- base64 -w0 $ca
 if($LASTEXITCODE){throw 'CA ausente'}
 $cert=[Security.Cryptography.X509Certificates.X509Certificate2]::new([Convert]::FromBase64String($data))
 if($cert.Subject -ne "CN=Lojas MM Development Root CA - $id" -or $cert.HasPrivateKey){throw 'CA inesperada'}
 $hash=([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($cert.RawData))).Replace('-','')
 if($hash -ne $Fingerprint){throw "Confira SHA256 no Ubuntu e informe -Fingerprint $hash"}
 if(Test-Path "Cert:\LocalMachine\Root\$($cert.Thumbprint)"){return}
 $store=[Security.Cryptography.X509Certificates.X509Store]::new('Root','LocalMachine')
 $store.Open('ReadWrite')
 try{if(!(Test-Path "Cert:\LocalMachine\Root\$($cert.Thumbprint)")){$store.Add($cert)}}finally{$store.Close()}
 return
}
if($Action -eq 'Shortcut'){
 $link=Join-Path ([Environment]::GetFolderPath('Desktop')) 'Arcane WSL.lnk'
 if(Test-Path $link){return}
 $l=(New-Object -ComObject WScript.Shell).CreateShortcut($link)
 $l.TargetPath="$env:windir\System32\wsl.exe"
 $l.Arguments="-d $Distro --cd ~ -- bash mm-local/open-arcane"
 $l.WindowStyle=7
 $l.Save()
 return
}

$hostsFile="$env:windir\System32\drivers\etc\hosts"
$lines=@(Get-Content $hostsFile | Where-Object { (($_ -split '#')[0] -split '\s+') -contains $domain })
if($lines | Where-Object {$_ -notmatch '^\s*127\.0\.0\.1\s'}){throw 'Conflito em hosts'}
if(!$lines.Count -and !(New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())).IsInRole('Administrators')){throw 'Execute Site como administrador do mesmo usuario para atualizar hosts'}
$script=wsl.exe -d $Distro -- wslpath -u ("$PSScriptRoot\site.sh".Replace('\','/'))
if($LASTEXITCODE){throw 'Caminho WSL invalido'}
wsl.exe -d $Distro -u root -- bash $script $Slug $Port
if($LASTEXITCODE){throw 'Falha no Caddy'}
if(!$lines.Count){[IO.File]::AppendAllText($hostsFile,"`r`n127.0.0.1 $domain`r`n")}
Write-Output "https://$domain"

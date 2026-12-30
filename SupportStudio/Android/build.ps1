param([string]$Sdk="$PSScriptRoot/../../../work/android",[string]$Java="C:/Program Files/Android/openjdk/jdk-21.0.8",[string]$Out="$PSScriptRoot/../../../outputs")
$ErrorActionPreference='Stop'
$env:JAVA_HOME=$Java
$tools="$Sdk/android-15"
$jar="$Sdk/android-35/android.jar"
$dest=Join-Path $Sdk ("apk-"+[guid]::NewGuid().ToString('N'))
New-Item -Type Directory "$dest/classes","$dest/dex" |Out-Null
function Invoke-Checked([string]$exe,[string[]]$options) { & $exe @options; if($LASTEXITCODE -ne 0){throw "Failed: $exe"} }
Invoke-Checked "$tools/aapt2.exe" @('compile','--dir',"$PSScriptRoot/res",'-o',"$dest/res.zip")
Invoke-Checked "$tools/aapt2.exe" @('link','-A',"$PSScriptRoot/assets",'-I',$jar,'--manifest',"$PSScriptRoot/AndroidManifest.xml",'-o',"$dest/base.apk","$dest/res.zip")
Invoke-Checked "$Java/bin/javac.exe" @('-encoding','UTF-8','-source','8','-target','8','-classpath',$jar,'-d',"$dest/classes","$PSScriptRoot/Main.java")
Invoke-Checked "$Java/bin/jar.exe" @('cf',"$dest/classes.jar",'-C',"$dest/classes",'.')
Invoke-Checked "$Java/bin/java.exe" @('-cp',"$tools/lib/d8.jar",'com.android.tools.r8.D8','--min-api','26','--lib',$jar,'--output',"$dest/dex","$dest/classes.jar")
Invoke-Checked "$Java/bin/jar.exe" @('uf',"$dest/base.apk",'-C',"$dest/dex",'classes.dex')
Invoke-Checked "$tools/zipalign.exe" @('-f','4',"$dest/base.apk","$dest/aligned.apk")
$key="$Sdk/lughacare-demo.jks"
if(!(Test-Path $key)){Invoke-Checked "$Java/bin/keytool.exe" @('-genkeypair','-alias','androiddebugkey','-dname','CN=LughaCare Demo','-keystore',$key,'-keyalg','RSA','-keysize','2048','-validity','3000','-storepass','android','-keypass','android')}
Invoke-Checked "$Java/bin/java.exe" @('-jar',"$tools/lib/apksigner.jar",'sign','--ks',$key,'--ks-pass','pass:android','--out',"$Out/LughaCare.apk","$dest/aligned.apk")
Invoke-Checked "$Java/bin/java.exe" @('-jar',"$tools/lib/apksigner.jar",'verify','--verbose',"$Out/LughaCare.apk")
& "$tools/aapt2.exe" dump badging "$Out/LughaCare.apk" |Select-Object -First 12


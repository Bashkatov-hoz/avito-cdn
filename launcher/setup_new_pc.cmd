@echo off
chcp 65001 >nul
set "RAW=https://raw.githubusercontent.com/Bashkatov-hoz/avito-cdn/arena/cbfe2c67-avito-cdn"
powershell -NoProfile -Command "$d=Join-Path $env:USERPROFILE 'Desktop\ozon-builder'; New-Item -ItemType Directory -Force -Path $d | Out-Null; $raw='%RAW%'; $files=@(@('launcher/ozon_launcher.py','ozon_launcher.py','2'),@('launcher/ozon_builder.ico','ozon_builder.ico','2'),@('tools/fix_tip.py','fix_tip.py','3'),@('tools/publish_one.py','publish_one.py','2'),@('tools/trim_photos.py','trim_photos.py','1')); foreach($f in $files){Invoke-WebRequest ($raw+'/'+$f[0]+'?v='+$f[2]) -OutFile (Join-Path $d $f[1])}; Write-Output ('DOWNLOADED: '+($files.Count))"
cd /d "%USERPROFILE%\Desktop\ozon-builder"
python -c "p='ozon_launcher.py';s=open(p,encoding='utf-8').read();t='    root.iconbitmap(ICO)';s=s.replace(t,'    try:\n        root.iconbitmap(ICO)\n    except Exception:\n        pass');open(p,'w',encoding='utf-8',newline='\n').write(s);import ast;ast.parse(s);print('LAUNCHER OK')"
powershell -NoProfile -Command "$d=Join-Path $env:USERPROFILE 'Desktop\ozon-builder'; $py=(Get-Command python.exe -ErrorAction Stop).Source; $pw=Join-Path (Split-Path $py) 'pythonw.exe'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $env:USERPROFILE 'Desktop\Ozon Builder.lnk')); $s.TargetPath=$pw; $s.Arguments='ozon_launcher.py'; $s.WorkingDirectory=$d; $s.IconLocation=(Join-Path $d 'ozon_builder.ico')+',0'; $s.Description='Ozon Builder'; $s.Save(); 'EXISTS_PYW='+(Test-Path $pw); 'TARGET='+$s.TargetPath; 'ARGS='+$s.Arguments; 'WORKDIR='+$s.WorkingDirectory; 'ICON='+$s.IconLocation"
if exist "output\ozon_cards.json" python fix_tip.py
if exist "ozon_builder.py" (python -m py_compile ozon_builder.py && echo APP_OK) else (echo NO_OZON_BUILDER_PY)

@echo off
setlocal
for /f "delims=" %%G in ('where git.exe 2^>nul') do (
  if exist "%%~dpG..\bin\bash.exe" (
    "%%~dpG..\bin\bash.exe" "%~dp0paperclaw.sh" %*
    goto :finished
  )
)
echo Git for Windows with Bash is required. 1>&2
exit /b 1
:finished
exit /b %errorlevel%

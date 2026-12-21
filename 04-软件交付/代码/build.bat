@echo off
rem 从源代码构建 Windows 可执行程序（目录模式，非单文件）
rem 在 04-软件交付\代码 目录下执行本脚本
cd /d %~dp0
pyinstaller --noconfirm --clean --windowed --name RepoHotPredictor ^
  --icon app.ico ^
  --add-data "models;models" ^
  --add-data "samples;samples" ^
  --add-data "app.ico;." ^
  --exclude-module IPython --exclude-module pytest --exclude-module setuptools ^
  --exclude-module pip --exclude-module notebook --exclude-module sphinx ^
  app.py
echo.
echo 构建完成：dist\RepoHotPredictor\RepoHotPredictor.exe

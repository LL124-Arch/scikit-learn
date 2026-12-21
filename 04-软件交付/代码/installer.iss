; 开源仓库热度预测 安装程序脚本（Inno Setup 6）
; 在 04-软件交付\代码 目录下执行：iscc installer.iss

[Setup]
AppName=开源仓库热度预测
AppVersion=1.0
AppPublisher=梁钦胜
DefaultDirName={autopf}\RepoHotPredictor
DefaultGroupName=开源仓库热度预测
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=开源仓库热度预测-安装程序
SetupIconFile=app.ico
UninstallDisplayIcon={app}\RepoHotPredictor.exe
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest

[Languages]
Name: "chinesesimplified"; MessagesFile: "ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："

[Files]
Source: "dist\RepoHotPredictor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "samples\样例数据.csv"; DestDir: "{app}\samples"; Flags: ignoreversion

[Icons]
Name: "{autodesktop}\开源仓库热度预测"; Filename: "{app}\RepoHotPredictor.exe"; Tasks: desktopicon
Name: "{group}\开源仓库热度预测"; Filename: "{app}\RepoHotPredictor.exe"
Name: "{group}\卸载 开源仓库热度预测"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\RepoHotPredictor.exe"; Description: "运行 开源仓库热度预测"; Flags: nowait postinstall skipifsilent

#ifndef PayloadDir
  #error PayloadDir must point to the staged application.
#endif

[Setup]
AppId={{ACF029E4-86CB-49FB-BBC2-BEA2437E900A}
AppName=BabelDOC Local
AppVersion=1.1.0
VersionInfoVersion=1.1.0.0
AppPublisher=CoffeeShark13
AppPublisherURL=https://github.com/CoffeeShark13/babeldoc-ollama-local
DefaultDirName={localappdata}\Programs\BabelDOC Local
DefaultGroupName=BabelDOC Local
DisableProgramGroupPage=yes
AllowNoIcons=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputBaseFilename=BabelDOC-Local-install-x64
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern dynamic windows11
WizardSizePercent=120
WizardResizable=yes
DisableWelcomePage=no
LicenseFile=..\LICENSE
ArchiveExtraction=full
RestartApplications=no
UninstallDisplayIcon={app}\BabelDOC Local.exe
SetupIconFile=..\static\app-icon.ico

[Languages]
Name: "chinesetraditional"; MessagesFile: "ChineseTraditional.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
chinesetraditional.WelcomeLabel2=此精靈會安裝 Python、PDF 翻譯元件和 Gemma 4 E2B 翻譯模型。您可以沿用主機 Ollama，或由精靈安裝 Ollama，之後也能在 PowerShell 使用。%n%n需要網路連線和至少 12 GB 可用空間。%n%n安裝完成後，從開始功能表開啟 BabelDOC Local 即可使用。
english.WelcomeLabel2=Install Python, PDF translation components, and Gemma 4 E2B. Reuse the host's Ollama, or let this wizard install Ollama for use in PowerShell and other tools.%n%nAn internet connection and at least 12 GB of free space are required.%n%nOpen BabelDOC Local from the Start menu after installation.
chinesetraditional.PurgeData=是否一併刪除本工具下載的模型、翻譯紀錄、譯文、字型快取及日誌？%n%n選「是」完整移除，選「否」保留資料。此動作會永久刪除本工具保存的譯文。%n%n資料位置：%1
english.PurgeData=Also delete this tool's downloaded models, translation history, translated PDFs, fonts, caches, and logs?%n%nChoose Yes for complete removal, or No to keep data. Saved translations will be permanently deleted.%n%nData location: %1
chinesetraditional.PurgeSharedData=是否刪除 BabelDOC 的翻譯紀錄、譯文、字型快取及日誌？%n%n此動作會永久刪除下列資料夾的內容。%n%n資料位置：%1
english.PurgeSharedData=Delete BabelDOC translation history, translated PDFs, fonts, caches, and logs?%n%nThis permanently removes the contents of the folder below.%n%nData location: %1
chinesetraditional.PreparingModel=正在下載模型並驗證翻譯環境，請保持網路連線。
english.PreparingModel=Downloading the model and checking the translation environment. Keep the internet connection available.
chinesetraditional.OllamaPage=選擇 Ollama 使用方式
english.OllamaPage=Choose how to use Ollama
chinesetraditional.OllamaDescription=共用主機 Ollama 時，PowerShell 下載的模型也能在本工具使用。
english.OllamaDescription=Sharing the host's Ollama makes models downloaded in PowerShell available here.
chinesetraditional.SharedOllama=共用主機 Ollama（偵測到既有安裝時會沿用）
english.SharedOllama=Share the host's Ollama (reuse an existing installation when detected)
chinesetraditional.PrivateOllama=使用本工具專屬 Ollama 和模型目錄
english.PrivateOllama=Use a private Ollama runtime and model directory
chinesetraditional.NewOllama=目前找不到主機 Ollama。精靈會使用官方安裝程式，讓您之後可在 PowerShell 執行 ollama。
english.NewOllama=Host Ollama was not found. The wizard will run the official installer, making ollama available in new PowerShell sessions.
chinesetraditional.KeepOllama=Ollama 是由本工具代為安裝的。是否也要解除安裝 Ollama？%n%n選「否」可保留 Ollama，之後繼續在 PowerShell 或其他工具使用。%n%n選「是」會開啟 Ollama 官方解除安裝視窗，您可以在該視窗決定是否刪除模型。%n%nOllama 位置：%1
english.KeepOllama=This tool installed Ollama. Also uninstall Ollama?%n%nChoose No to keep using Ollama in PowerShell and other tools.%n%nChoose Yes to open the official Ollama uninstaller, where you can decide whether to remove models.%n%nOllama location: %1

[Files]
; pip's generated console wrappers and direct URL metadata may contain build-machine paths.
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Excludes: "\python\Lib\site-packages\bin\*,direct_url.json"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#VcRedist}"; DestName: "vc_redist.x64.exe"; Flags: dontcopy
Source: "{tmp}\babeldoc-ollama.zip"; DestDir: "{app}\ollama"; Flags: external extractarchive recursesubdirs ignoreversion; Check: InstallPrivateOllama

[Icons]
Name: "{group}\BabelDOC Local"; Filename: "{app}\BabelDOC Local.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\BabelDOC Local"; Filename: "{app}\BabelDOC Local.exe"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{group}\Stop BabelDOC Local"; Filename: "{app}\stop.cmd"; WorkingDir: "{app}"
Name: "{group}\Uninstall BabelDOC Local"; Filename: "{uninstallexe}"
Name: "{group}\Repair BabelDOC Local"; Filename: "{app}\repair.cmd"; WorkingDir: "{app}"

[Run]
Filename: "{app}\BabelDOC Local.exe"; WorkingDir: "{app}"; Description: "Start BabelDOC Local"; Flags: postinstall shellexec nowait skipifsilent unchecked; Check: InstallationReady

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\__pycache__"
Type: files; Name: "{app}\ollama.ini"

[Code]
const
  OllamaUrl = 'https://github.com/ollama/ollama/releases/download/v0.40.19/ollama-windows-amd64.zip';
  OllamaHash = '0114b9f103d783b96f14390cf7f11d0fa360040b3ee9941f370fdee503cca308';
  OllamaSetupUrl = 'https://github.com/ollama/ollama/releases/download/v0.40.19/OllamaSetup.exe';
  OllamaSetupHash = '8b5714e2516809bd8b95d136d42846df2d98b87df514cd5508eb69b5e5f43143';
  OllamaRegistryKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{44E83376-CE68-45EB-8FC1-393500EB558C}_is1';
var
  DownloadPage: TDownloadWizardPage;
  RemoveData: Boolean;
  SetupReady: Boolean;
  OllamaPage: TInputOptionWizardPage;
  OllamaDirectoryPage: TInputDirWizardPage;
  ExistingOllama: String;
  SharedOllamaOwned: Boolean;
  RemoveSharedOllama: Boolean;
  SharedUninstaller: String;
  ReuseRuntime: Boolean;

function UsePrivateOllama(): Boolean;
begin
  Result := OllamaPage.SelectedValueIndex = 1;
end;

function InstallPrivateOllama(): Boolean;
begin
  Result := UsePrivateOllama() and not ReuseRuntime;
end;

function FindExistingOllama(): String;
var
  Directory: String;
begin
  Result := FileSearch('ollama.exe', GetEnv('PATH'));
  if Result <> '' then Exit;
  if RegQueryStringValue(HKCU, OllamaRegistryKey, 'InstallLocation', Directory) or
     RegQueryStringValue(HKLM, OllamaRegistryKey, 'InstallLocation', Directory) then begin
    Result := AddBackslash(Directory) + 'ollama.exe';
    if FileExists(Result) then Exit;
  end;
  Result := ExpandConstant('{localappdata}\Programs\Ollama\ollama.exe');
  if not FileExists(Result) then Result := '';
end;

function GetCurrentProcessId(): LongWord;
  external 'GetCurrentProcessId@kernel32.dll stdcall';

function InstallationReady(): Boolean;
begin
  Result := SetupReady;
end;

function AppDataDirectory(Param: String): String;
begin
  Result := GetEnv('LOCALAPPDATA');
  if Result = '' then
    Result := ExpandConstant('{localappdata}');
  Result := ExpandFileName(AddBackslash(Result) + 'BabelDOC Local');
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDirectory: String;
  Code: Integer;
  Parameters: String;
begin
  if (CurUninstallStep = usPostUninstall) and RemoveData then begin
    DataDirectory := AppDataDirectory('');
    Log('Removing tool-owned data directory: ' + DataDirectory);
    if DirExists(DataDirectory) then
      if not DelTree(DataDirectory, True, True, True) then
        MsgBox('Some data files could not be removed. Close applications using these files and remove: ' +
          DataDirectory, mbError, MB_OK);
  end;
  if (CurUninstallStep = usPostUninstall) and RemoveSharedOllama then begin
    Parameters := '';
    if UninstallSilent then Parameters := '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART';
    if not ShellExec('open', SharedUninstaller, Parameters, '', SW_SHOWNORMAL, ewWaitUntilTerminated, Code) then
      MsgBox('Open Windows Settings > Apps to uninstall Ollama. / 請從 Windows 設定的應用程式清單移除 Ollama。', mbError, MB_OK);
  end;
end;

procedure InitializeWizard();
var
  Location: TNewStaticText;
  PreviousMode, PreviousConfig, PreviousExecutable: String;
begin
  WizardForm.WelcomeLabel2.Caption := CustomMessage('WelcomeLabel2');
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing), SetupMessage(msgPreparingDesc), nil);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;
  ExistingOllama := FindExistingOllama();
  PreviousConfig := AddBackslash(WizardDirValue()) + 'ollama.ini';
  PreviousMode := GetIniString('Ollama', 'Mode', 'shared', PreviousConfig);
  PreviousExecutable := GetIniString('Ollama', 'Executable', '', PreviousConfig);
  if (PreviousMode = 'shared') and FileExists(PreviousExecutable) then
    ExistingOllama := PreviousExecutable;
  OllamaPage := CreateInputOptionPage(wpLicense, CustomMessage('OllamaPage'), CustomMessage('OllamaDescription'), '', True, False);
  OllamaPage.Add(CustomMessage('SharedOllama'));
  OllamaPage.Add(CustomMessage('PrivateOllama'));
  OllamaPage.SelectedValueIndex := 0;
  if (ExpandConstant('{param:OLLAMAMODE|}') = 'private') or
     ((ExpandConstant('{param:OLLAMAMODE|}') = '') and (PreviousMode = 'private')) then
    OllamaPage.SelectedValueIndex := 1;
  Location := TNewStaticText.Create(WizardForm);
  Location.Parent := OllamaPage.Surface;
  Location.Left := 0;
  Location.Top := ScaleY(110);
  Location.Width := OllamaPage.SurfaceWidth;
  Location.Height := ScaleY(100);
  Location.AutoSize := False;
  Location.WordWrap := True;
  if ExistingOllama <> '' then
    Location.Caption := 'Ollama: ' + ExistingOllama
  else
    Location.Caption := CustomMessage('NewOllama');
  OllamaDirectoryPage := CreateInputDirPage(OllamaPage.ID, 'Ollama', CustomMessage('OllamaDescription'),
    'Ollama installation directory / Ollama 安裝位置', False, '');
  OllamaDirectoryPage.Add('Ollama:');
  OllamaDirectoryPage.Values[0] := ExpandConstant('{localappdata}\Programs\Ollama');
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := (PageID = OllamaDirectoryPage.ID) and (UsePrivateOllama() or (ExistingOllama <> ''));
end;

function StopApplication(): Boolean;
var
  Code: Integer;
begin
  Result := True;
  if FileExists(ExpandConstant('{app}\python\python.exe')) then
    Result := Exec(ExpandConstant('{app}\python\python.exe'),
      '-B -X utf8 "' + ExpandConstant('{app}\launcher.py') + '" --stop',
      ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
  Archive, Config, Mode: String;
begin
  Result := '';
  Config := ExpandConstant('{app}\ollama.ini');
  Mode := GetIniString('Ollama', 'Mode', '', Config);
  { In-app upgrades reuse the already prepared runtime. An ordinary launch
    of the installer remains available to repair or replace the environment. }
  ReuseRuntime := (ExpandConstant('{param:UPDATE|0}') = '1') and
    FileExists(ExpandConstant('{app}\installed.mode')) and
    FileExists(AddBackslash(AppDataDirectory('')) + 'installation-ready.json') and
    ((UsePrivateOllama() and (Mode = 'private') and FileExists(ExpandConstant('{app}\ollama\ollama.exe'))) or
     (not UsePrivateOllama() and (Mode = 'shared') and FileExists(ExistingOllama) and
      (CompareText(GetIniString('Ollama', 'Executable', '', Config), ExistingOllama) = 0)));
  SharedOllamaOwned := (ExistingOllama <> '') and
    (GetIniString('Ollama', 'InstalledByBabelDOC', '0', ExpandConstant('{app}\ollama.ini')) = '1') and
    (CompareText(GetIniString('Ollama', 'Executable', '', ExpandConstant('{app}\ollama.ini')), ExistingOllama) = 0);
  if not StopApplication() then begin
    Result := 'Close BabelDOC Local and try again. / 請關閉 BabelDOC Local 後重試。';
    Exit;
  end;
  if not FileExists(ExpandConstant('{sys}\msvcp140.dll')) or
     not FileExists(ExpandConstant('{sys}\vcruntime140_1.dll')) then begin
    ExtractTemporaryFile('vc_redist.x64.exe');
    if not ShellExec('runas', ExpandConstant('{tmp}\vc_redist.x64.exe'),
      '/install /passive /norestart', '', SW_SHOWNORMAL, ewWaitUntilTerminated, Code) then begin
      Result := 'Microsoft Visual C++ installation was not completed. / 請完成 Microsoft Visual C++ 安裝。';
      Exit;
    end;
    if Code = 3010 then begin
      NeedsRestart := True;
      Result := 'Restart Windows, then run this installer again. / 請重新啟動 Windows，再執行本安裝程式。';
      Exit;
    end;
    if Code <> 0 then begin
      Result := 'Microsoft Visual C++ installer error: ' + IntToStr(Code);
      Exit;
    end;
  end;
  if ReuseRuntime then Exit;
  if not UsePrivateOllama() then begin
    if ExistingOllama <> '' then Exit;
    DownloadPage.Clear;
    DownloadPage.Add(OllamaSetupUrl, 'OllamaSetup.exe', OllamaSetupHash);
    DownloadPage.Show;
    try
      try
        DownloadPage.Download;
      except
        Result := GetExceptionMessage;
      end;
    finally
      DownloadPage.Hide;
    end;
    Exit;
  end;
  Archive := ExpandConstant('{param:OLLAMAARCHIVE|}');
  if Archive <> '' then begin
    if GetSHA256OfFile(Archive) <> OllamaHash then
      Result := 'The Ollama archive checksum does not match the official release.'
    else if not FileCopy(Archive, ExpandConstant('{tmp}\babeldoc-ollama.zip'), False) then
      Result := 'Unable to stage the Ollama archive.';
    Exit;
  end;
  DownloadPage.Clear;
  DownloadPage.Add(OllamaUrl, 'babeldoc-ollama.zip', OllamaHash);
  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
    except
      Result := GetExceptionMessage;
    end;
  finally
    DownloadPage.Hide;
  end;
end;

procedure InstallLog(const S: String; const Error, FirstLine: Boolean);
var
  Value: String;
  Separator, Percent: Integer;
begin
  Log(S);
  if Pos('BABELDOC_PROGRESS=', S) = 1 then begin
    Value := Copy(S, 19, MaxInt);
    Separator := Pos('|', Value);
    Percent := StrToIntDef(Copy(Value, 1, Separator - 1), 0);
    WizardForm.ProgressGauge.Position := Percent;
    WizardForm.StatusLabel.Caption := Copy(Value, Separator + 1, MaxInt);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
  Mode, Executable, Owned: String;
begin
  if CurStep = ssPostInstall then begin
    if ReuseRuntime then begin
      SetupReady := Exec(ExpandConstant('{app}\python\python.exe'),
        '-B -X utf8 "' + ExpandConstant('{app}\worker.py') + '" --check-runtime',
        ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0);
      if not SetupReady then
        RaiseException('PDF runtime check failed. Open Repair BabelDOC Local from the Start menu.');
      Exit;
    end;
    Mode := 'private';
    Executable := '';
    Owned := '0';
    if not UsePrivateOllama() then begin
      Mode := 'shared';
      Executable := ExistingOllama;
      if Executable = '' then begin
        Executable := AddBackslash(OllamaDirectoryPage.Values[0]) + 'ollama.exe';
        SharedOllamaOwned := not RegKeyExists(HKCU, OllamaRegistryKey);
      end;
      if SharedOllamaOwned then Owned := '1';
    end;
    if not Exec(ExpandConstant('{app}\python\python.exe'),
      '-B -X utf8 "' + ExpandConstant('{app}\installer_runtime.py') + '" --configure ' + Mode +
      ' --executable "' + Executable + '" --owned ' + Owned,
      ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
      RaiseException('Unable to save the Ollama configuration.');
    if (Mode = 'shared') and (ExistingOllama = '') then begin
      if not Exec(ExpandConstant('{tmp}\OllamaSetup.exe'),
        '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR="' + OllamaDirectoryPage.Values[0] + '"',
        '', SW_SHOWNORMAL, ewWaitUntilTerminated, Code) or (Code <> 0) then
        RaiseException('The official Ollama installer did not complete. Exit code: ' + IntToStr(Code));
      if not FileExists(Executable) then
        RaiseException('Ollama was not found at the selected installation directory.');
    end;
    WizardForm.StatusLabel.Caption := CustomMessage('PreparingModel');
    WizardForm.ProgressGauge.Min := 0;
    WizardForm.ProgressGauge.Max := 100;
    WizardForm.ProgressGauge.Position := 0;
    SetupReady := ExecAndLogOutput(ExpandConstant('{app}\python\python.exe'),
      '-B -u -X utf8 "' + ExpandConstant('{app}\installer_runtime.py') + '" --parent-pid ' + IntToStr(GetCurrentProcessId()),
      ExpandConstant('{app}'), SW_SHOWNORMAL, ewWaitUntilTerminated, Code, @InstallLog) and (Code = 0);
    if not SetupReady then
      RaiseException('Model or PDF setup failed. Open Repair BabelDOC Local from the Start menu to retry. See ' +
        AppDataDirectory('') + '\logs\install-error.log');
  end;
end;

function InitializeUninstall(): Boolean;
var
  Choice: Integer;
  OllamaDirectory, RecordedExecutable, PurgeMessage: String;
begin
  RemoveSharedOllama := False;
  RemoveData := ExpandConstant('{param:PURGEDATA|0}') = '1';
  if not UninstallSilent then begin
    PurgeMessage := CustomMessage('PurgeData');
    if GetIniString('Ollama', 'Mode', '', ExpandConstant('{app}\ollama.ini')) = 'shared' then
      PurgeMessage := CustomMessage('PurgeSharedData');
    Choice := MsgBox(FmtMessage(PurgeMessage, [AppDataDirectory('')]),
      mbConfirmation, MB_YESNOCANCEL);
    if Choice = IDCANCEL then begin
      Result := False;
      Exit;
    end;
    RemoveData := Choice = IDYES;
  end;
  if (GetIniString('Ollama', 'Mode', '', ExpandConstant('{app}\ollama.ini')) = 'shared') and
     (GetIniString('Ollama', 'InstalledByBabelDOC', '0', ExpandConstant('{app}\ollama.ini')) = '1') and
     RegQueryStringValue(HKCU, OllamaRegistryKey, 'InstallLocation', OllamaDirectory) then begin
    RecordedExecutable := GetIniString('Ollama', 'Executable', '', ExpandConstant('{app}\ollama.ini'));
    SharedUninstaller := AddBackslash(OllamaDirectory) + 'unins000.exe';
    if (CompareText(RecordedExecutable, AddBackslash(OllamaDirectory) + 'ollama.exe') = 0) and FileExists(SharedUninstaller) then begin
      if UninstallSilent then
        RemoveSharedOllama := ExpandConstant('{param:REMOVEOLLAMA|0}') = '1'
      else begin
        Choice := MsgBox(FmtMessage(CustomMessage('KeepOllama'), [OllamaDirectory]), mbConfirmation, MB_YESNOCANCEL or MB_DEFBUTTON2);
        if Choice = IDCANCEL then begin
          Result := False;
          Exit;
        end;
        RemoveSharedOllama := Choice = IDYES;
      end;
    end;
  end;
  Result := StopApplication();
  if not Result then
    MsgBox('Close BabelDOC Local before uninstalling. / 請關閉 BabelDOC Local 後再解除安裝。', mbError, MB_OK);
end;

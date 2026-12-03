#ifndef PayloadDir
  #error PayloadDir must point to the staged application.
#endif

[Setup]
AppId={{ACF029E4-86CB-49FB-BBC2-BEA2437E900A}
AppName=BabelDOC Local
AppVersion=0.2.0-preview.1
VersionInfoVersion=0.2.0.0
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
UninstallDisplayIcon={app}\python\python.exe

[Languages]
Name: "chinesetraditional"; MessagesFile: "ChineseTraditional.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
chinesetraditional.WelcomeLabel2=此精靈會安裝 Python、PDF 翻譯元件、專屬 Ollama 和 Gemma 4 E2B 翻譯模型。%n%n需要網路連線和至少 12 GB 可用空間。Ollama 和模型下載可能需要數分鐘。%n%n安裝完成後，從開始功能表開啟 BabelDOC Local 即可使用。
english.WelcomeLabel2=Install Python, PDF translation components, a private Ollama runtime, and the Gemma 4 E2B translation model.%n%nAn internet connection and at least 12 GB of free space are required. Downloads may take several minutes.%n%nOpen BabelDOC Local from the Start menu after installation.
chinesetraditional.PurgeData=是否一併刪除本工具下載的模型、翻譯紀錄、譯文、字型快取及日誌？%n%n選「是」完整移除，選「否」保留資料。此動作會永久刪除本工具保存的譯文。%n%n資料位置：%1
english.PurgeData=Also delete this tool's downloaded models, translation history, translated PDFs, fonts, caches, and logs?%n%nChoose Yes for complete removal, or No to keep data. Saved translations will be permanently deleted.%n%nData location: %1
chinesetraditional.PreparingModel=正在下載模型並驗證翻譯環境，請保持網路連線。
english.PreparingModel=Downloading the model and checking the translation environment. Keep the internet connection available.

[Files]
; pip's generated console wrappers and direct URL metadata may contain build-machine paths.
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Excludes: "\python\Lib\site-packages\bin\*,direct_url.json"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#VcRedist}"; DestName: "vc_redist.x64.exe"; Flags: dontcopy
Source: "{tmp}\babeldoc-ollama.zip"; DestDir: "{app}\ollama"; Flags: external extractarchive recursesubdirs ignoreversion

[Icons]
Name: "{group}\BabelDOC Local"; Filename: "{app}\start.cmd"; WorkingDir: "{app}"
Name: "{group}\Stop BabelDOC Local"; Filename: "{app}\stop.cmd"; WorkingDir: "{app}"
Name: "{group}\Uninstall BabelDOC Local"; Filename: "{uninstallexe}"
Name: "{group}\Repair BabelDOC Local"; Filename: "{app}\repair.cmd"; WorkingDir: "{app}"

[Run]
Filename: "{app}\start.cmd"; WorkingDir: "{app}"; Description: "Start BabelDOC Local"; Flags: postinstall shellexec nowait skipifsilent unchecked; Check: InstallationReady

[UninstallDelete]
Type: filesandordirs; Name: "{app}\__pycache__"

[Code]
const
  OllamaUrl = 'https://github.com/ollama/ollama/releases/download/v0.40.19/ollama-windows-amd64.zip';
  OllamaHash = '0114b9f103d783b96f14390cf7f11d0fa360040b3ee9941f370fdee503cca308';
var
  DownloadPage: TDownloadWizardPage;
  RemoveData: Boolean;
  SetupReady: Boolean;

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
begin
  if (CurUninstallStep = usPostUninstall) and RemoveData then begin
    DataDirectory := AppDataDirectory('');
    Log('Removing tool-owned data directory: ' + DataDirectory);
    if DirExists(DataDirectory) then
      if not DelTree(DataDirectory, True, True, True) then
        MsgBox('Some data files could not be removed. Close applications using these files and remove: ' +
          DataDirectory, mbError, MB_OK);
  end;
end;

procedure InitializeWizard();
begin
  WizardForm.WelcomeLabel2.Caption := CustomMessage('WelcomeLabel2');
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing), SetupMessage(msgPreparingDesc), nil);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;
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
  Archive: String;
begin
  Result := '';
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
begin
  if CurStep = ssPostInstall then begin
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
begin
  RemoveData := ExpandConstant('{param:PURGEDATA|0}') = '1';
  if not UninstallSilent then begin
    Choice := MsgBox(FmtMessage(CustomMessage('PurgeData'), [AppDataDirectory('')]),
      mbConfirmation, MB_YESNOCANCEL);
    if Choice = IDCANCEL then begin
      Result := False;
      Exit;
    end;
    RemoveData := Choice = IDYES;
  end;
  Result := StopApplication();
  if not Result then
    MsgBox('Close BabelDOC Local before uninstalling. / 請關閉 BabelDOC Local 後再解除安裝。', mbError, MB_OK);
end;

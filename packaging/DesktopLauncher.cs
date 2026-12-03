using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("BabelDOC Local")]
[assembly: AssemblyCompany("CoffeeShark13")]
[assembly: AssemblyVersion("1.0.0.0")]

internal static class Program
{
    internal const string Url = "http://127.0.0.1:7860";

    [STAThread]
    private static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        bool created;
        using (var mutex = new Mutex(true, "Local\\BabelDOC-Local-Desktop", out created))
        {
            if (!created)
            {
                if (Ready()) OpenBrowser();
                return;
            }
            try
            {
                Application.Run(new DesktopApplication(Array.IndexOf(args, "--no-browser") < 0));
            }
            catch (Exception error)
            {
                MessageBox.Show(error.Message, "BabelDOC Local", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }

    internal static bool Ready()
    {
        try
        {
            var request = WebRequest.Create(Url + "/api/health");
            request.Proxy = null;
            request.Timeout = 400;
            using (var response = request.GetResponse())
            using (var reader = new StreamReader(response.GetResponseStream()))
                return reader.ReadToEnd().Contains("babeldoc-local");
        }
        catch (WebException) { return false; }
    }

    internal static void OpenBrowser()
    {
        try { Process.Start(new ProcessStartInfo(Url) { UseShellExecute = true }); }
        catch (Exception error)
        {
            MessageBox.Show("請在瀏覽器開啟 / Open in a browser:\n" + Url + "\n\n" + error.Message,
                "BabelDOC Local", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
    }
}

internal sealed class DesktopApplication : ApplicationContext
{
    private readonly Control dispatcher = new Control();
    private readonly NotifyIcon tray;
    private readonly Icon icon;
    private readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer();
    private readonly Process backend;
    private readonly string logPath;
    private readonly string stopMarker;
    private readonly object logLock = new object();
    private readonly bool showBrowser;
    private bool opened;
    private bool closing;

    internal DesktopApplication(bool openBrowser)
    {
        showBrowser = openBrowser;
        dispatcher.CreateControl();
        string root = Application.StartupPath;
        string localData = Environment.GetEnvironmentVariable("LOCALAPPDATA") ??
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        string logs = Path.Combine(localData, "BabelDOC Local", "logs");
        Directory.CreateDirectory(logs);
        logPath = Path.Combine(logs, "desktop.log");
        stopMarker = Path.Combine(localData, "BabelDOC Local", "runtime", "stop-requested");
        if (File.Exists(stopMarker)) File.Delete(stopMarker);
        icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        var menu = new ContextMenuStrip();
        menu.Items.Add("開啟翻譯介面 / Open", null, delegate { Program.OpenBrowser(); });
        menu.Items.Add("結束程式 / Exit", null, delegate { ExitThread(); });
        tray = new NotifyIcon { Icon = icon, Text = "BabelDOC Local", ContextMenuStrip = menu, Visible = true };
        tray.DoubleClick += delegate { Program.OpenBrowser(); };

        backend = new Process();
        backend.StartInfo = new ProcessStartInfo(Path.Combine(root, "python", "python.exe"))
        {
            Arguments = "-B -X utf8 \"" + Path.Combine(root, "launcher.py") + "\" --no-browser --parent-pid " + Process.GetCurrentProcess().Id,
            WorkingDirectory = root,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8
        };
        backend.OutputDataReceived += WriteLog;
        backend.ErrorDataReceived += WriteLog;
        backend.EnableRaisingEvents = true;
        backend.Exited += delegate
        {
            if (!closing && !dispatcher.IsDisposed)
            {
                try { dispatcher.BeginInvoke((Action)BackendExited); }
                catch (InvalidOperationException) { }
            }
        };
        backend.Start();
        backend.BeginOutputReadLine();
        backend.BeginErrorReadLine();
        timer.Interval = 500;
        timer.Tick += delegate
        {
            if (Program.Ready())
            {
                timer.Stop();
                if (showBrowser && !opened) { opened = true; Program.OpenBrowser(); }
            }
        };
        timer.Start();
    }

    private void WriteLog(object sender, DataReceivedEventArgs args)
    {
        if (args.Data == null) return;
        lock (logLock)
        {
            try { File.AppendAllText(logPath, args.Data + Environment.NewLine, Encoding.UTF8); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }
    }

    private void BackendExited()
    {
        if (closing) return;
        if (backend.ExitCode != 0 && !File.Exists(stopMarker))
            MessageBox.Show("啟動失敗，請查看紀錄 / Startup failed. See:\n" + logPath,
                "BabelDOC Local", MessageBoxButtons.OK, MessageBoxIcon.Error);
        else if (showBrowser && !opened && Program.Ready())
            Program.OpenBrowser();
        ExitThread();
    }

    protected override void ExitThreadCore()
    {
        if (closing) return;
        closing = true;
        timer.Stop();
        tray.Visible = false;
        if (!backend.HasExited)
        {
            backend.Kill();
            backend.WaitForExit(10000);
        }
        backend.Dispose();
        timer.Dispose();
        tray.ContextMenuStrip.Dispose();
        tray.Dispose();
        icon.Dispose();
        dispatcher.Dispose();
        base.ExitThreadCore();
    }
}

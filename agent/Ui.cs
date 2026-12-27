// The Rika Agent's settings window (agent/ui/settings.html, built by tools/build_agent_ui.py, embedded in the exe),
// the setup checks it shows, and the self-installer behind its "Start as admin" fix.
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security;
using System.Security.Principal;
using System.Text;
using System.Text.Json;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Win32;

namespace RikaAgent;

/// A dark window hosting the HTML UI. The page posts {type: ready|set|fix, ...}; we post the whole state as JSON.
sealed class SettingsWindow : Form
{
    readonly WebView2 web = new() { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.FromArgb(10, 10, 12) };
    readonly Action<JsonElement> onMessage;
    bool ready;
    string? pending;

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int value, int size);

    public SettingsWindow(Icon icon, Action<JsonElement> onMessage)
    {
        this.onMessage = onMessage;
        Text = "Rika Settings";
        Icon = icon;
        ClientSize = new Size(840, 640);
        MinimumSize = new Size(700, 520);
        BackColor = Color.FromArgb(10, 10, 12);
        StartPosition = FormStartPosition.CenterScreen;
        Controls.Add(web);
        _ = Init();
    }

    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        int on = 1;
        DwmSetWindowAttribute(Handle, 20, ref on, sizeof(int));   // dark title bar (DWMWA_USE_IMMERSIVE_DARK_MODE)
    }

    async Task Init()
    {
        try
        {
            // the default data folder would sit next to the exe (Program Files): keep it in the user's profile
            var data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "RikaAgent", "WebView2");
            var env = await CoreWebView2Environment.CreateAsync(null, data);
            await web.EnsureCoreWebView2Async(env);
            var s = web.CoreWebView2.Settings;
            s.AreDevToolsEnabled = s.AreDefaultContextMenusEnabled = s.IsStatusBarEnabled = s.IsZoomControlEnabled = false;
            s.AreBrowserAcceleratorKeysEnabled = false;
            web.CoreWebView2.NewWindowRequested += (_, e) => e.Handled = true;
            web.CoreWebView2.WebMessageReceived += (_, e) =>
            {
                JsonElement msg;
                try { msg = JsonDocument.Parse(e.WebMessageAsJson).RootElement.Clone(); }
                catch { return; }
                if (msg.TryGetProperty("type", out var t) && t.GetString() == "ready")
                {
                    ready = true;
                    if (pending != null) web.CoreWebView2.PostWebMessageAsJson(pending);
                }
                onMessage(msg);
            };
            using var res = typeof(SettingsWindow).Assembly.GetManifestResourceStream("RikaAgent.ui.settings.html")!;
            web.CoreWebView2.NavigateToString(new StreamReader(res).ReadToEnd());
        }
        catch (Exception ex)
        {
            Log.Write("settings window: " + ex.Message);
            MessageBox.Show("The settings window needs the Microsoft Edge WebView2 Runtime (part of Windows 11).\n\n" + ex.Message,
                "Rika Settings", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            Close();
        }
    }

    /// Save what the window shows (a tab of it) as a PNG: RikaAgent.exe --settings-shot file.png [tab]
    public async Task Shot(string path, string tab)
    {
        await web.ExecuteScriptAsync($"window.showTab && window.showTab({JsonSerializer.Serialize(tab)})");
        await Task.Delay(600);
        using var fs = File.Create(path);
        await web.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png, fs);
    }

    /// Show this state (JSON). Before the page is ready, the latest one waits.
    public void Post(string json)
    {
        if (ready) web.CoreWebView2.PostWebMessageAsJson(json);
        else pending = json;
    }
}

/// What Rika needs on this PC, for the Setup tab: (id, state ok|warn|optional, title, detail, action label or null).
static class Setup
{
    public record Check(string id, string state, string title, string detail, string? action);

    static string Home => Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);

    public static List<Check> Run(string? port, bool tempOn)
    {
        var list = new List<Check>
        {
            port != null
                ? new("rika", "ok", "Rika is connected", $"On {port}.", null)
                : new("rika", "warn", "Rika isn't connected", "Plug her in with a USB data cable (some cables only charge).", null),
        };
        bool admin = Metrics.IsAdmin(), task = Installer.HasTask();
        list.Add(admin && task
            ? new("admin", "ok", "Starts with Windows as admin", "Needed to read the CPU temperature. Runs from Program Files.", null)
            : new("admin", "warn", "Start with Windows as admin", "Needed for the CPU temperature. One Windows prompt, then automatic at every login.", "Set up"));
        bool pawn = Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\PawnIO") != null;
        list.Add(!pawn
            ? new("pawnio", "warn", "Temperature driver (PawnIO)", "Not installed: Rika can't read the CPU temperature. Free, from pawnio.eu; restart after installing.", "Get PawnIO")
            : tempOn
                ? new("pawnio", "ok", "Temperature driver (PawnIO)", "Installed; temperature is on.", null)
                : new("pawnio", admin ? "warn" : "optional", "Temperature driver (PawnIO)",
                    admin ? "Installed, but no sensor answered. Restart the PC." : "Installed. Temperature turns on once the agent runs as admin.", null));
        var ext = Directory.Exists(Path.Combine(Home, ".vscode", "extensions")) &&
                  Directory.GetDirectories(Path.Combine(Home, ".vscode", "extensions"), "rika-desk.rika-companion-*").Length > 0;
        var vsix = Installer.Vsix();
        list.Add(ext
            ? new("vscode", "ok", "VS Code extension", "Installed: Rika reacts to your VS Code builds.", null)
            : new("vscode", "warn", "VS Code extension", vsix != null ? "Not installed: Rika won't see your VS Code builds." :
                "Not installed: Rika won't see your VS Code builds. Install rika-companion .vsix in VS Code (Extensions > ... > Install from VSIX).",
                vsix != null ? "Install" : null));
        var claudeDir = Path.Combine(Home, ".claude");
        var settings = Path.Combine(claudeDir, "settings.json");
        bool hooked = File.Exists(settings) && File.ReadAllText(settings).Contains("claude-hook.js");
        list.Add(!Directory.Exists(claudeDir)
            ? new("claude", "optional", "Claude Code hook", "Claude Code isn't installed here. Optional.", null)
            : hooked
                ? new("claude", "ok", "Claude Code hook", "Connected: Rika reacts when Claude runs your builds.", null)
                : new("claude", "warn", "Claude Code hook", "Not connected. In VS Code, run the command \"Rika: Connect Claude Code\".", null));
        bool node = (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';')
            .Any(d => d.Length > 0 && File.Exists(Path.Combine(d.Trim(), "node.exe")));
        list.Add(node
            ? new("node", "ok", "Node.js", "Found. The Claude Code hook needs it.", null)
            : new("node", hooked || Directory.Exists(claudeDir) ? "warn" : "optional", "Node.js",
                "Not found. Only the Claude Code hook needs it.", "Get Node.js"));
        return list;
    }

    /// The Setup tab's fix buttons.
    public static void Fix(string id)
    {
        try
        {
            switch (id)
            {
                case "admin": Installer.Elevate("--install"); break;
                case "pawnio": Open("https://pawnio.eu"); break;
                case "node": Open("https://nodejs.org"); break;
                case "vscode":
                    if (Installer.Vsix() is string v)
                        Process.Start(new ProcessStartInfo("cmd", $"/c code --install-extension \"{v}\" --force") { CreateNoWindow = true, UseShellExecute = false });
                    break;
            }
        }
        catch (Exception e) { Log.Write($"fix {id}: {e.Message}"); }       // e.g. the Windows prompt was cancelled
    }

    static void Open(string url) => Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
}

/// RikaAgent.exe --install: copy to Program Files and start at every login as admin (Task Scheduler, highest
/// privileges: no prompt at login). --uninstall removes the task. Both ask for admin once if needed.
static class Installer
{
    const string RunKey = @"Software\Microsoft\Windows\CurrentVersion\Run";
    static string Dir => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "RikaAgent");

    public static bool HasTask() => Run("schtasks", "/query /tn RikaAgent") == 0;

    /// A rika-companion-*.vsix shipped next to the exe, if any.
    public static string? Vsix() =>
        Directory.GetFiles(Path.GetDirectoryName(Environment.ProcessPath)!, "rika-companion-*.vsix").OrderBy(f => f).LastOrDefault();

    public static void Elevate(string arg) =>
        Process.Start(new ProcessStartInfo(Environment.ProcessPath!, arg) { UseShellExecute = true, Verb = "runas" });

    public static void Install()
    {
        if (!Metrics.IsAdmin()) { Elevate("--install"); return; }
        var self = Environment.ProcessPath!;
        var exe = Path.Combine(Dir, "RikaAgent.exe");
        foreach (var p in Process.GetProcessesByName("RikaAgent"))                 // free the exe and the USB port
            if (p.Id != Environment.ProcessId) { try { p.Kill(); p.WaitForExit(5000); } catch { } }
        Directory.CreateDirectory(Dir);
        if (!string.Equals(Path.GetFullPath(self), Path.GetFullPath(exe), StringComparison.OrdinalIgnoreCase))
        {
            File.Copy(self, exe, true);
            foreach (var v in Directory.GetFiles(Path.GetDirectoryName(self)!, "rika-companion-*.vsix"))
                File.Copy(v, Path.Combine(Dir, Path.GetFileName(v)), true);
        }
        var user = SecurityElement.Escape(WindowsIdentity.GetCurrent().Name);
        var xml = $"""
            <?xml version="1.0" encoding="UTF-16"?>
            <Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
              <Triggers><LogonTrigger><Enabled>true</Enabled><UserId>{user}</UserId></LogonTrigger></Triggers>
              <Principals><Principal id="Author"><UserId>{user}</UserId><LogonType>InteractiveToken</LogonType><RunLevel>HighestAvailable</RunLevel></Principal></Principals>
              <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
                <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><ExecutionTimeLimit>PT0S</ExecutionTimeLimit><Enabled>true</Enabled></Settings>
              <Actions Context="Author"><Exec><Command>{SecurityElement.Escape(exe)}</Command></Exec></Actions>
            </Task>
            """;
        var tmp = Path.Combine(Path.GetTempPath(), "rika_task.xml");
        File.WriteAllText(tmp, xml, Encoding.Unicode);
        int rc = Run("schtasks", $"/create /tn RikaAgent /xml \"{tmp}\" /f");
        File.Delete(tmp);
        using (var k = Registry.CurrentUser.OpenSubKey(RunKey, writable: true)) k?.DeleteValue("RikaAgent", false);   // no second, non-admin copy
        Log.Write($"install: task {(rc == 0 ? "created" : "FAILED " + rc)}, exe {exe}");
        Run("schtasks", "/run /tn RikaAgent");
    }

    public static void Uninstall()
    {
        if (!Metrics.IsAdmin()) { Elevate("--uninstall"); return; }
        foreach (var p in Process.GetProcessesByName("RikaAgent"))
            if (p.Id != Environment.ProcessId) { try { p.Kill(); p.WaitForExit(5000); } catch { } }
        Run("schtasks", "/delete /tn RikaAgent /f");
        Log.Write("uninstall: task removed (delete " + Dir + " by hand if you like)");
    }

    static int Run(string file, string args)
    {
        try
        {
            using var p = Process.Start(new ProcessStartInfo(file, args)
                { CreateNoWindow = true, UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true })!;
            p.StandardOutput.ReadToEnd();
            p.WaitForExit(10_000);
            return p.ExitCode;
        }
        catch { return -1; }
    }
}

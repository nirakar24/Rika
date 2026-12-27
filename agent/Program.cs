// Rika Agent: a small tray app that runs while the PC is on (started at login).
//   - finds Rika (Pico, USB VID 2E8A) and sends her, as text lines over USB serial:
//       T y mo d h mi s wd     the time: on (re)connect and every 60 s
//       M cpu ram disk temp    system metrics every 2 s (percent, percent, percent, deg C or "-")
//       P play|pause pos len title<TAB>artist / P none   now playing (Windows media controls): on change + every ~6 s
//   - forwards lines from the VS Code extension / Claude Code hook, received on \\.\pipe\rika
//   - reads K play|next|prev back from Rika (the knob on her Music screen) and drives the media player
// The port stays open while connected (two-way). Tray "Pause" frees it, e.g. for mpremote.
// CPU temperature needs admin rights (LibreHardwareMonitor); without them it's "-" and Rika hides it.
//
// RikaAgent.exe --selftest   prints the port and one round of metrics, then exits (no tray)
using System.Globalization;
using System.IO.Pipes;
using System.IO.Ports;
using System.Text;
using System.Text.Json;
using Windows.Media.Control;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Principal;
using Microsoft.Win32;

namespace RikaAgent;

static class Program
{
    [STAThread]
    static void Main(string[] args)
    {
        if (args.Contains("--install")) { Installer.Install(); return; }
        if (args.Contains("--uninstall")) { Installer.Uninstall(); return; }
        if (args.Contains("--selftest"))
        {
            SelfTest.Run();
            return;
        }
        using var single = new Mutex(true, "Local\\RikaAgent", out bool first);
        if (!first)                                           // already running: maybe ask it to show its window
        {
            if (args.Contains("--settings")) PipeInbox.Tell("UI open");
            return;
        }
        Log.Write($"start: admin={Metrics.IsAdmin()} exe={Environment.ProcessPath}");
        ApplicationConfiguration.Initialize();
        Application.Run(new TrayApp());
    }
}

// ---------------------------------------------------------------- a small log (ProgramData: readable without admin)
static class Log
{
    static readonly string Path = System.IO.Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "RikaAgent", "agent.log");
    static readonly object Gate = new();

    // a non-admin copy can't write to the admin's ProgramData log: it uses the user's own folder instead
    static readonly string UserPath = System.IO.Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "RikaAgent", "agent.log");

    public static void Write(string line)
    {
        lock (Gate)
        {
            foreach (var path in new[] { Path, UserPath })
            {
                try
                {
                    Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path)!);
                    if (File.Exists(path) && new FileInfo(path).Length > 100_000) File.Delete(path);   // keep it small
                    File.AppendAllText(path, $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} {line}{Environment.NewLine}");
                    return;
                }
                catch { }
            }
        }
    }
}

// ---------------------------------------------------------------- finding and talking to Rika
static class Pico
{
    const string Vid = "VID_2E8A";

    /// COM port of a currently attached Pico, or null.
    public static string? FindPort()
    {
        var present = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        using (var map = Registry.LocalMachine.OpenSubKey(@"HARDWARE\DEVICEMAP\SERIALCOMM"))
            if (map != null)
                foreach (var n in map.GetValueNames())
                    if (map.GetValue(n) is string port) present.Add(port);
        using var usb = Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Enum\USB");
        if (usb == null) return null;
        foreach (var dev in usb.GetSubKeyNames().Where(k => k.StartsWith(Vid, StringComparison.OrdinalIgnoreCase)))
        {
            using var devKey = usb.OpenSubKey(dev);
            if (devKey == null) continue;
            foreach (var inst in devKey.GetSubKeyNames())
            {
                using var p = devKey.OpenSubKey(inst + @"\Device Parameters");
                if (p?.GetValue("PortName") is string port && present.Contains(port)) return port;
            }
        }
        return null;
    }

    public static string TimeLine(DateTime t) =>
        $"T {t.Year} {t.Month} {t.Day} {t.Hour} {t.Minute} {t.Second} {((int)t.DayOfWeek + 6) % 7}";
}

/// The open USB serial connection to Rika: lines out, "K ..." knob commands in (on a reader thread).
sealed class PicoLink
{
    readonly Action<string> onKey, onReport;
    SerialPort? sp;
    public PicoLink(Action<string> onKey, Action<string> onReport) { this.onKey = onKey; this.onReport = onReport; }

    public string? Port => sp?.PortName;

    public bool Open(string port)
    {
        try
        {
            // DTR on: the Pico's USB serial only sends to a host that has the port "connected"
            var s = new SerialPort(port, 115200) { DtrEnable = true, NewLine = "\n", WriteTimeout = 1000 };
            s.Open();
            sp = s;
            new Thread(() => Read(s)) { IsBackground = true, Name = "rika-serial" }.Start();
            return true;
        }
        catch (Exception e) { Log.Write($"open {port}: {e.Message}"); Close(); return false; }   // busy or gone
    }

    void Read(SerialPort s)
    {
        try
        {
            while (true)
            {
                var line = s.ReadLine().Trim();               // also sees her error output: only K / R lines count
                if (line.StartsWith("K ")) onKey(line[2..]);
                else if (line.StartsWith("R ")) onReport(line[2..]);
            }
        }
        catch { }                                             // closed or unplugged
    }

    public bool Send(string line)
    {
        if (sp == null) return false;
        try { sp.WriteLine(line); return true; }
        catch { Close(); return false; }
    }

    public void Close()
    {
        try { sp?.Close(); } catch { }
        sp = null;
    }
}

// ---------------------------------------------------------------- now playing (Windows media controls)
// The same system API Lyra uses: covers Spotify, browsers, VLC, ... anything that shows in the volume flyout.
sealed class Media
{
    GlobalSystemMediaTransportControlsSessionManager? mgr;

    GlobalSystemMediaTransportControlsSessionManager Mgr =>
        mgr ??= Get(GlobalSystemMediaTransportControlsSessionManager.RequestAsync());

    /// (what changed-detection compares, the P line to send)
    public (string Key, string Line) Now()
    {
        try
        {
            var s = Mgr.GetCurrentSession();
            if (s == null) return ("none", "P none");
            var props = Get(s.TryGetMediaPropertiesAsync());
            if (string.IsNullOrWhiteSpace(props.Title)) return ("none", "P none");
            // a title in a script her font lacks (Japanese, Hindi...) cleans to "": still a song, keep the controls
            string title = Clean(props.Title, 40), artist = Clean(props.Artist, 30);
            if (title == "") title = "Unknown title";
            bool playing = s.GetPlaybackInfo().PlaybackStatus == GlobalSystemMediaTransportControlsSessionPlaybackStatus.Playing;
            var tl = s.GetTimelineProperties();
            double len = Math.Max(0, (tl.EndTime - tl.StartTime).TotalSeconds);
            // Position is as of LastUpdatedTime, not now (browsers report rarely): extrapolate while playing
            var pos = tl.Position + (playing ? DateTimeOffset.Now - tl.LastUpdatedTime : TimeSpan.Zero);
            double at = Math.Clamp(pos.TotalSeconds, 0, len > 0 ? len : double.MaxValue);
            string state = playing ? "play" : "pause";
            return ($"{state}|{title}|{artist}", $"P {state} {(int)at} {(int)len} {title}\t{artist}");
        }
        catch { mgr = null; return ("none", "P none"); }
    }

    public void Do(string cmd)
    {
        try
        {
            var s = Mgr.GetCurrentSession();
            if (s == null) return;
            var op = cmd switch
            {
                "play" => s.TryTogglePlayPauseAsync(),
                "next" => s.TrySkipNextAsync(),
                "prev" => s.TrySkipPreviousAsync(),
                _ => null,
            };
            if (op != null) Get(op);
        }
        catch { mgr = null; }
    }

    // WinRT call with a time limit: a player that never answers must not freeze the agent
    static T Get<T>(Windows.Foundation.IAsyncOperation<T> op)
    {
        var t = op.AsTask();
        if (!t.Wait(2000)) throw new TimeoutException();
        return t.Result;
    }

    /// Rika's font is ASCII: fold accents (é -> e), drop what can't be shown, no tabs, cap the length.
    public static string Clean(string? s, int max)
    {
        var sb = new StringBuilder();
        foreach (var ch in (s ?? "").Normalize(NormalizationForm.FormD))
        {
            if (CharUnicodeInfo.GetUnicodeCategory(ch) == UnicodeCategory.NonSpacingMark) continue;
            if (ch >= ' ' && ch < 127) sb.Append(ch);
            else if (char.IsWhiteSpace(ch)) sb.Append(' ');
        }
        var t = string.Join(' ', sb.ToString().Split(' ', StringSplitOptions.RemoveEmptyEntries));
        return t.Length > max ? t[..max].TrimEnd() : t;
    }
}

// ---------------------------------------------------------------- system metrics
sealed class Metrics : IDisposable
{
    [StructLayout(LayoutKind.Sequential)] struct FILETIME { public uint Lo, Hi; public ulong V => ((ulong)Hi << 32) | Lo; }
    [DllImport("kernel32.dll")] static extern bool GetSystemTimes(out FILETIME idle, out FILETIME kernel, out FILETIME user);
    [StructLayout(LayoutKind.Sequential)]
    struct MEMORYSTATUSEX { public uint Length, Load; public ulong TotalPhys, AvailPhys, TotalPage, AvailPage, TotalVirt, AvailVirt, AvailExt; }
    [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref MEMORYSTATUSEX m);

    ulong lastIdle, lastTotal;
    LibreHardwareMonitor.Hardware.Computer? lhm;
    public bool TempSupported => lhm != null;

    public Metrics()
    {
        Cpu();                                                    // prime the CPU delta
        if (IsAdmin())
        {
            try
            {
                lhm = new LibreHardwareMonitor.Hardware.Computer { IsCpuEnabled = true };
                lhm.Open();
                if (Temp() == null) { lhm.Close(); lhm = null; }  // no readable sensor on this machine
            }
            catch { lhm = null; }
        }
    }

    public static bool IsAdmin() => new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator);

    /// CPU load % since the previous call (Task Manager's measure).
    public int Cpu()
    {
        GetSystemTimes(out var idle, out var kernel, out var user);
        ulong total = kernel.V + user.V;                          // kernel time includes idle
        ulong dIdle = idle.V - lastIdle, dTotal = total - lastTotal;
        lastIdle = idle.V;
        lastTotal = total;
        return dTotal == 0 ? 0 : (int)Math.Round(100.0 * (dTotal - dIdle) / dTotal);
    }

    public static int Ram()
    {
        var m = new MEMORYSTATUSEX { Length = (uint)Marshal.SizeOf<MEMORYSTATUSEX>() };
        return GlobalMemoryStatusEx(ref m) ? (int)m.Load : 0;
    }

    public static int Disk(string root = @"C:\")
    {
        var d = new DriveInfo(root);
        return d.IsReady ? (int)Math.Round(100.0 * (d.TotalSize - d.TotalFreeSpace) / d.TotalSize) : 0;
    }

    /// Hottest CPU package/core temperature in deg C, or null if unavailable.
    public int? Temp()
    {
        if (lhm == null) return null;
        float? best = null;
        foreach (var hw in lhm.Hardware)
        {
            hw.Update();
            foreach (var s in hw.Sensors)
                if (s.SensorType == LibreHardwareMonitor.Hardware.SensorType.Temperature && s.Value is float v && v > 0 && v < 125)
                    best = best == null ? v : Math.Max(best.Value, v);
        }
        return best == null ? null : (int)Math.Round(best.Value);
    }

    public void Dispose() => lhm?.Close();
}

// ---------------------------------------------------------------- inbox for the extension / Claude hook
sealed class PipeInbox
{
    public const string Name = "rika";
    readonly Action<string> onLine;
    public PipeInbox(Action<string> onLine) { this.onLine = onLine; }

    public void Start() => new Thread(Loop) { IsBackground = true, Name = "rika-pipe" }.Start();

    void Loop()
    {
        while (true)
        {
            try
            {
                // Running elevated (for temperature), the default pipe DACL would shut out the non-elevated
                // VS Code extension and Claude hook. Allow exactly this user account (same SID, any elevation).
                var acl = new PipeSecurity();
                // (CreateNewInstance: the next listener is opened while a client is still being served)
                acl.AddAccessRule(new PipeAccessRule(WindowsIdentity.GetCurrent().User!,
                    PipeAccessRights.ReadWrite | PipeAccessRights.CreateNewInstance, AccessControlType.Allow));
                var server = NamedPipeServerStreamAcl.Create(Name, PipeDirection.In,
                    NamedPipeServerStream.MaxAllowedServerInstances, PipeTransmissionMode.Byte, PipeOptions.None, 0, 0, acl);
                server.WaitForConnection();
                // Serve this client on its own thread and listen again right away: a client (or a handler) that
                // hangs must never leave the pipe without a listener (2026-12-06 it vanished: ENOENT for everyone).
                new Thread(() => Serve(server)) { IsBackground = true, Name = "rika-pipe-client" }.Start();
            }
            catch (Exception e) { Log.Write("pipe: " + e.Message); Thread.Sleep(2000); }
        }
    }

    void Serve(NamedPipeServerStream server)
    {
        try
        {
            using (server)
            using (var r = new StreamReader(server))
            {
                string? line;
                while ((line = r.ReadLine()) != null)
                    if (Allowed(line)) onLine(line.Trim());
            }
        }
        catch (Exception e) { Log.Write("pipe client: " + e.Message); }
    }

    /// Send one line to the running agent (e.g. "UI open" from a second RikaAgent.exe --settings).
    public static void Tell(string line)
    {
        try
        {
            using var c = new NamedPipeClientStream(".", Name, PipeDirection.Out);
            c.Connect(1000);
            using var w = new StreamWriter(c);
            w.WriteLine(line);
        }
        catch { }
    }

    /// Only the protocol's own messages are forwarded (E build result, S say, T time), plus "UI open" for the agent.
    public static bool Allowed(string line)
    {
        line = line.Trim();
        return line is "UI open" or "AGENT pause" or "AGENT resume" ||
               line.Length is > 1 and < 200 && (line.StartsWith("E ") || line.StartsWith("S ") || line.StartsWith("T "));
    }
}

// ---------------------------------------------------------------- the tray app
sealed class TrayApp : ApplicationContext
{
    const string RunKey = @"Software\Microsoft\Windows\CurrentVersion\Run";
    readonly NotifyIcon tray;
    readonly ToolStripMenuItem status, pause, autostart;
    SettingsWindow? window;
    Dictionary<string, int>? rikaSettings;               // her settings, as she last reported them (R line)
    (int cpu, int ram, int disk, int? temp)? lastM;
    List<Setup.Check> setup = new();
    readonly Metrics metrics = NewMetrics();

    static Metrics NewMetrics()
    {
        Log.Write("metrics: opening sensors");
        var m = new Metrics();
        Log.Write($"metrics: ready, temperature {(m.TempSupported ? "on" : "off")}");
        return m;
    }
    readonly Media media = new();
    readonly PicoLink link;
    readonly System.Threading.Timer tick;
    readonly object gate = new();
    bool paused;
    int ticks, disk;
    DateTime lastTime = DateTime.MinValue;
    string? lastMusic;

    public TrayApp()
    {
        status = new ToolStripMenuItem("Looking for Rika...") { Enabled = false };
        pause = new ToolStripMenuItem("Pause (free the USB port)", null, (_, _) => { paused = !paused; pause!.Checked = paused; });
        autostart = Installer.HasTask()   // RikaAgent.exe --install: starts elevated at login (temperature)
            ? new ToolStripMenuItem("Starts with Windows (as admin)") { Checked = true, Enabled = false }
            : new ToolStripMenuItem("Start with Windows", null, (_, _) => ToggleAutostart()) { Checked = IsAutostart() };
        var menu = new ContextMenuStrip();
        menu.Items.AddRange(new ToolStripItem[] {
            new ToolStripMenuItem("Settings...", null, (_, _) => OpenSettings()) { Font = new Font(menu.Font, FontStyle.Bold) },
            status, new ToolStripSeparator(), pause, autostart,
            new ToolStripMenuItem(metrics.TempSupported ? "Temperature: on" : "Temperature: needs admin (off)") { Enabled = false },
            new ToolStripSeparator(), new ToolStripMenuItem("Quit", null, (_, _) => Quit()) });
        tray = new NotifyIcon { Icon = MakeIcon(), Text = "Rika", Visible = true, ContextMenuStrip = menu };
        tray.DoubleClick += (_, _) => OpenSettings();
        ui = SynchronizationContext.Current!;   // installed by WinForms when the menu (a Control) was created

        Log.Write("tray: menu ready");
        link = new PicoLink(OnKey, OnReport);
        new PipeInbox(line =>
        {
            if (line == "UI open") { ui.Post(_ => OpenSettings(), null); return; }   // for the agent itself
            if (line is "AGENT pause" or "AGENT resume")       // free / retake the USB port (e.g. to flash Rika)
            {
                lock (gate) { paused = line == "AGENT pause"; if (paused) link.Close(); }
                ui.Post(_ => pause.Checked = paused, null);
                Log.Write(line);
                return;
            }
            lock (gate) { if (!paused) link.Send(line); }
        }).Start();
        var argv = Environment.GetCommandLineArgs();
        if (argv.Contains("--settings")) ui.Post(_ => OpenSettings(), null);
        int shot = Array.IndexOf(argv, "--settings-shot");       // test aid: open, wait for Rika, save a PNG, quit
        if (shot > 0 && shot + 1 < argv.Length)
        {
            ui.Post(_ => OpenSettings(), null);
            var t = new System.Windows.Forms.Timer { Interval = 12_000 };
            t.Tick += async (_, _) =>
            {
                t.Stop();
                try { await window!.Shot(argv[shot + 1], shot + 2 < argv.Length ? argv[shot + 2] : "setup"); }
                catch (Exception e) { Log.Write("shot: " + e.Message); }
                Quit();
            };
            t.Start();
        }
        disk = Metrics.Disk();
        tick = new System.Threading.Timer(_ => Tick(), null, 0, 2000);
        Log.Write("tray: started");
    }

    void Tick()
    {
        lock (gate)
        {
            if (ticks < 3) Log.Write($"tick {ticks}: port={link.Port ?? "none"}");
            if (paused) { link.Close(); SetStatus("Paused (USB port free)"); return; }
            bool fresh = false;
            if (link.Port == null)
            {
                var found = Pico.FindPort();
                if (found == null) { SetStatus("Rika not connected"); return; }
                if (!link.Open(found)) { SetStatus($"{found} is busy (mpremote?)"); return; }
                fresh = true;                                     // (re)connected: sync the clock right away
                lastMusic = null;
                rikaSettings = null;
            }
            ticks++;
            if (ticks % 30 == 0) disk = Metrics.Disk();           // disk every 60 s
            var now = DateTime.Now;
            if (fresh || now - lastTime > TimeSpan.FromSeconds(60))
            {
                if (!link.Send(Pico.TimeLine(now))) { SetStatus("Rika not connected"); return; }
                lastTime = now;
            }
            if (rikaSettings == null) link.Send("Q");             // ask for her settings until she answers
            int? temp = ticks % 3 == 0 || fresh ? metrics.Temp() : lastTemp;   // temperature every ~6 s
            lastTemp = temp;
            lastM = (metrics.Cpu(), Metrics.Ram(), disk, temp);
            var m = $"M {lastM.Value.cpu} {lastM.Value.ram} {disk} {(temp?.ToString() ?? "-")}";
            if (!link.Send(m) || !SendMusic(ticks % 3 == 0)) { SetStatus("Rika not connected"); return; }
            SetStatus($"Connected ({link.Port})");
        }
        if (window != null) PushState(ticks % 8 == 0);            // live readings; setup checks every ~16 s
    }

    // ------------------------------------------------------------ settings window
    void OpenSettings()
    {
        if (window == null || window.IsDisposed)
        {
            window = new SettingsWindow(tray.Icon!, OnWindowMessage);
            window.FormClosed += (_, _) => window = null;
        }
        window.Show();
        window.Activate();
    }

    // from the page (UI thread)
    void OnWindowMessage(JsonElement msg)
    {
        switch (msg.GetProperty("type").GetString())
        {
            case "ready":
                PushState(true);
                break;
            case "set":
                var values = msg.GetProperty("values").EnumerateObject()
                    .Where(v => v.Value.ValueKind == JsonValueKind.Number).ToDictionary(v => v.Name, v => v.Value.GetInt32());
                ThreadPool.QueueUserWorkItem(_ => SendSettings(values));
                break;
            case "fix":
                Setup.Fix(msg.GetProperty("id").GetString() ?? "");
                break;
        }
    }

    /// C lines to Rika, a few keys per line (her lines are short); she answers with an R line.
    void SendSettings(Dictionary<string, int> values)
    {
        var parts = values.Where(v => v.Key.All(c => char.IsAsciiLetterLower(c) || c == '_')).Select(v => $"{v.Key}={v.Value}").ToList();
        lock (gate)
        {
            for (int i = 0; i < parts.Count; i += 6)
                link.Send("C " + string.Join(" ", parts.Skip(i).Take(6)));
        }
    }

    // a settings report from Rika (serial reader thread)
    void OnReport(string body)
    {
        var d = new Dictionary<string, int>();
        foreach (var kv in body.Split(' ', StringSplitOptions.RemoveEmptyEntries))
        {
            var (k, v) = (kv.Split('=')[0], kv.Split('=').ElementAtOrDefault(1));
            if (int.TryParse(v, out int n)) d[k] = n;
        }
        rikaSettings = d;
        PushState(false);
    }

    void PushState(bool checks)
    {
        var w = window;
        if (w == null) return;
        if (checks || setup.Count == 0) setup = Setup.Run(link.Port, metrics.TempSupported);
        var m = lastM;
        var json = JsonSerializer.Serialize(new
        {
            connected = link.Port != null,
            port = link.Port,
            settings = link.Port != null ? rikaSettings : null,
            metrics = m == null || link.Port == null ? null : new { cpu = m.Value.cpu, ram = m.Value.ram, disk = m.Value.disk, temp = m.Value.temp },
            setup,
        });
        ui.Post(_ => { if (!w.IsDisposed) w.Post(json); }, null);
    }

    // on change, or `always` (every ~6 s, so her progress bar stays in step)
    bool SendMusic(bool always)
    {
        var (key, line) = media.Now();
        if (!always && key == lastMusic) return true;
        lastMusic = key;
        return link.Send(line);
    }

    // the knob on Rika's Music screen (serial reader thread)
    void OnKey(string cmd)
    {
        media.Do(cmd);
        Thread.Sleep(400);                                        // let the player switch track / state
        lock (gate) { if (!paused) SendMusic(true); }
    }
    int? lastTemp;

    readonly SynchronizationContext ui;
    string? shown;

    // called from the timer thread: hop to the UI thread (the menu may never have been opened, so no handle)
    void SetStatus(string s)
    {
        if (shown == s) return;
        shown = s;
        Log.Write("status: " + s);
        ui.Post(_ => { status.Text = s; tray.Text = "Rika: " + s; }, null);
    }

    static bool IsAutostart()
    {
        using var k = Registry.CurrentUser.OpenSubKey(RunKey);
        return k?.GetValue("RikaAgent") != null;
    }

    void ToggleAutostart()
    {
        using var k = Registry.CurrentUser.OpenSubKey(RunKey, writable: true)!;
        if (IsAutostart()) k.DeleteValue("RikaAgent", false);
        else k.SetValue("RikaAgent", $"\"{Environment.ProcessPath}\"");
        autostart.Checked = IsAutostart();
    }

    void Quit()
    {
        tick.Dispose();
        lock (gate) link.Close();
        tray.Visible = false;
        metrics.Dispose();
        ExitThread();
    }

    // 16x16 tray icon drawn in code: a tiny white "R" on black, rounded corners (matches the OLED look)
    static Icon MakeIcon()
    {
        using var bmp = new Bitmap(16, 16);
        using (var g = Graphics.FromImage(bmp))
        {
            g.Clear(Color.Transparent);
            using var bg = new SolidBrush(Color.FromArgb(20, 20, 24));
            g.FillRectangle(bg, 1, 1, 14, 14);
            using var font = new Font("Segoe UI", 9f, FontStyle.Bold, GraphicsUnit.Pixel);
            TextRenderer.DrawText(g, "R", font, new Rectangle(0, 0, 16, 16), Color.White,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
        }
        return Icon.FromHandle(bmp.GetHicon());
    }
}

// ---------------------------------------------------------------- self-test (no tray)
static class SelfTest
{
    public static void Run()
    {
        AttachConsole(-1);
        Console.WriteLine($"admin: {Metrics.IsAdmin()}");
        Console.WriteLine($"port:  {Pico.FindPort() ?? "not found"}");
        using var m = new Metrics();
        Thread.Sleep(1000);
        Console.WriteLine($"cpu {m.Cpu()}%  ram {Metrics.Ram()}%  disk {Metrics.Disk()}%  temp {(m.Temp()?.ToString() ?? "- (needs admin / no sensor)")}");
        Console.WriteLine($"time line: {Pico.TimeLine(DateTime.Now)}");
        Console.WriteLine($"music: {new Media().Now().Line.Replace('\t', '|')}");
        if (Media.Clean("Beyoncé\t–  Halo 日本", 40) != "Beyonce Halo") { Console.WriteLine("FAIL clean"); Environment.Exit(1); }
        foreach (var (line, ok) in new[] { ("E pass", true), ("E fail claude", true), ("S hi", true), ("T 2026 1 1 0 0 0 0", true),
                                           ("rm -rf", false), ("", false), ("M 1 2 3 4", false) })
            if (PipeInbox.Allowed(line) != ok) { Console.WriteLine($"FAIL pipe filter: '{line}'"); Environment.Exit(1); }
        Console.WriteLine("pipe filter ok");
    }

    [DllImport("kernel32.dll")] static extern bool AttachConsole(int pid);
}

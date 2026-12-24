using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Lmod for Windows Setup")]
[assembly: AssemblyProduct("Lmod for Windows")]

class Setup {
    const string Registration = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\LmodWin";

    [STAThread]
    static int Main(string[] args) {
        bool extract = args.Length == 2 && args[0].Equals("/extract", StringComparison.OrdinalIgnoreCase);
        bool quiet = args.Length == 1 && args[0].Equals("/quiet", StringComparison.OrdinalIgnoreCase);
        if (args.Length != 0 && !extract && !quiet) return 2;
        bool interactive = !quiet && !extract;
        string version = Assembly.GetExecutingAssembly().GetName().Version.ToString(3);
        string root = null, staging = null, link = null;
        bool installed = false, createdKey = false, creatingLink = false;
        try {
            root = extract ? Path.GetFullPath(args[1]) :
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                             "Programs", "LmodWin");
            if (Directory.Exists(root) || File.Exists(root))
                throw new IOException("Destination exists. Uninstall the previous build first.\n" + root);
            if (!extract) {
                link = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),
                                    "Lmod for Windows.lnk");
                using (var existing = Registry.CurrentUser.OpenSubKey(Registration)) {
                    if (existing != null || File.Exists(link))
                        throw new IOException("An existing Lmod installation or shortcut was found.");
                }
            }
            if (interactive && MessageBox.Show("Install Lmod for Windows " + version +
                " for the current user?\n\n" + root + "\n\nThis adds Lmod to the Start menu.",
                "Lmod for Windows", MessageBoxButtons.OKCancel) != DialogResult.OK) return 1602;

            staging = root + ".install-" + Guid.NewGuid().ToString("N");
            Directory.CreateDirectory(staging);
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"))
            using (var zip = new ZipArchive(stream)) {
                zip.ExtractToDirectory(staging);
            }
            Directory.Move(staging, root);
            installed = true;
            if (extract) return 0;

            dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic shortcut = shell.CreateShortcut(link);
            shortcut.TargetPath = Path.Combine(root, "pythonw.exe");
            shortcut.Arguments = "-B \"" + Path.Combine(root, "desktop.py") + "\"";
            shortcut.WorkingDirectory = root;
            creatingLink = true;
            shortcut.Save();
            using (var key = Registry.CurrentUser.CreateSubKey(Registration)) {
                createdKey = true;
                key.SetValue("DisplayName", "Lmod for Windows (preview)");
                key.SetValue("DisplayVersion", version);
                key.SetValue("InstallLocation", root);
                key.SetValue("DisplayIcon", Path.Combine(root, "pythonw.exe"));
                key.SetValue("UninstallString", "\"" + Path.Combine(root, "pythonw.exe") +
                             "\" -B \"" + Path.Combine(root, "uninstall.py") + "\"");
            }
            if (interactive) MessageBox.Show("Open Lmod for Windows from Start.", "Installation complete");
            return 0;
        } catch (Exception e) {
            string error = e.Message;
            try {
                if (createdKey) Registry.CurrentUser.DeleteSubKey(Registration, false);
                if (creatingLink) File.Delete(link);
                if (installed) Directory.Delete(root, true);
                if (staging != null && Directory.Exists(staging)) Directory.Delete(staging, true);
            } catch (Exception cleanup) {
                error += "\nCleanup failed. " + cleanup.Message;
            }
            if (interactive) MessageBox.Show(error, "Installation failed");
            return 1;
        }
    }
}

using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;
using Microsoft.Win32;

class Setup {
    [STAThread]
    static int Main(string[] args) {
        bool extract = args.Length == 2 && args[0] == "/extract";
        string root = extract ? Path.GetFullPath(args[1]) :
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","LmodWin");
        try {
            if (!extract && MessageBox.Show("Install Lmod 9.5.1 for the current user?\n\n"+root+
                "\n\nThis will add Lmod to the Start menu.","Lmod for Windows",MessageBoxButtons.OKCancel) != DialogResult.OK) return 0;
            if (Directory.Exists(root)) throw new IOException("Destination exists. Uninstall the previous build first.\n"+root);
            Directory.CreateDirectory(root);
            using (var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"))
            using (var zip=new ZipArchive(stream)) {
                zip.ExtractToDirectory(root);
            }
            if(extract) return 0;
            string link=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"Lmod for Windows.lnk");
            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic shortcut=shell.CreateShortcut(link);
            shortcut.TargetPath=Path.Combine(root,"pythonw.exe");
            shortcut.Arguments="-B \""+Path.Combine(root,"desktop.py")+"\"";
            shortcut.WorkingDirectory=root;
            shortcut.Save();
            using(var key=Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\LmodWin")) {
                key.SetValue("DisplayName","Lmod for Windows (preview)");
                key.SetValue("DisplayVersion","9.5.1");
                key.SetValue("InstallLocation",root);
                key.SetValue("UninstallString","\""+Path.Combine(root,"pythonw.exe")+"\" -B \""+Path.Combine(root,"uninstall.py")+"\"");
            }
            MessageBox.Show("Open Lmod for Windows from the Start menu.","Installation complete");
            return 0;
        } catch(Exception e) {
            if(!extract) MessageBox.Show(e.Message,"Installation failed");
            return 1;
        }
    }
}

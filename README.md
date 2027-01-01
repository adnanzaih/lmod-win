# Lmod for Windows

**Preview for Windows x64** | [Deployment guide](DEPLOYMENT.md) | [Runtime notices](NOTICE.md)

Load and unload scientific software environments from a desktop app or PowerShell. Each shell can use a different set of tools without changing the system PATH.

![Lmod lists the available demo and legacy modules. Module details shows how demo/1.0 sets DEMO and updates PATH.](docs/screenshots/browse.png)

This independent port embeds the TACC Lmod 9.5.1 Lua engine with a Windows adapter, Tcl/Tk, Lua 5.4 via Lupa and a private CPython 3.14 runtime. It manages environments for software already installed on the machine. Only add trusted module trees. Discovery and display can execute modulefile code.

## Install and try it

Build the packages [from source](#development) or download the artifact from a successful **Windows packages** run in GitHub Actions. Extract the artifact before using it.

Download the installer or portable ZIP from [GitHub Releases](https://github.com/adnanzaih/lmod-win/releases). See [release instructions](DEPLOYMENT.md#publishing-a-release) for versioning and publishing.

For a development build, open a successful [Windows packages run](https://github.com/adnanzaih/lmod-win/actions/workflows/windows.yml) and download **LmodWin-win-x64-binaries** under Artifacts. Extract the entire archive and run `Lmod.cmd`. Keep the bundled executables, DLLs, scripts and modules together. The release portable ZIP contains the same files for a given build.

Run `LmodWin-<version>-win-x64-setup.exe`, accept the per-user install, and open **Lmod for Windows** from Start. The unsigned preview installs under %LOCALAPPDATA%\Programs\LmodWin. It leaves system PATH and PowerShell profiles alone. Uninstall through Windows Settings before installing another build. Store custom modules outside the installation folder.

Type `demo` in **Search**, select **demo/1.0**, and review **Module details**. Choose **Load**. The status changes to **Loaded** and the button changes to **Unload**.

![Search filtered to demo with one module loaded, the Unload button below the list, and Open PowerShell at the top right.](docs/screenshots/loaded.png)

Choose **Open PowerShell** and run `lmod-demo` to see the active demo. Unload the module and open a new shell to see the difference. Existing processes retain their environment.

GUI changes last until the app exits. Use **Save collection** to name the current selection. To reuse it later, add the same module folders with **Add folder**, then choose **Restore** and enter the collection name.

To use an existing PowerShell session, run the following commands. Local policy must permit PowerShell modules.

```powershell
Import-Module "$env:LOCALAPPDATA\Programs\LmodWin\Lmod.psm1"
module avail
module load demo
lmod-demo
module list
module show demo
module spider demo
module save workstation
module purge
module restore workstation
module unload demo
```

## Add software

Create a file such as D:\Modules\solver\2.0.lua, adapting the paths below. Select **Add folder** and choose D:\Modules or run `module use D:\Modules`.

```lua
help("Simulation tools")
whatis("Solver 2.0")
local root = "C:/Applications/Solver/2.0"
setenv("SOLVER_ROOT", root)
prepend_path("PATH", pathJoin(root,"bin"))
```

Inside Lmod, /C/Tools represents C:\Tools. Windows-facing PATH and MODULEPATH use semicolons. LOADEDMODULES uses Lmod's colon separator. The GUI reads terse availability and displays module show output. PowerShell exposes the underlying commands through module plus a basic ml shorthand.

## Compatibility limits

This is a preview. The full upstream regression suite has not run. Smoke tests cover Lua and simple Tcl modules, dependency and conflict handling, discovery, use, list, show, spider, purge, collections and GUI load/unload. Collection checks use modulefile content hashes. Missing-module diagnostics skip the Unix subprocess search.

The Windows bridge implements part of POSIX and LuaFileSystem. Unix process control, signals, shell scripts, source_sh, shell aliases/functions, external cache utilities and site hooks lack full Windows integration. Advanced Tcl, redirects, unusual delimiters, non-ASCII paths, UNC shares, symlinks and large hierarchies need further testing. Avoid Unix shell commands in modulefiles. Some commands may fail or have different output. PowerShell applies environment changes only. Windows command prompt has no dedicated integration.

## Development

The included `vendor/` directory contains the runtime sources from [TACC/Lmod](https://github.com/TACC/Lmod/tree/886f45a8828a90f4f41d5f3c3a81b3478e9fb6bf) and its [MIT license](vendor/License). Running `python tools/prepare.py` from the repository root regenerates `vendor/` from a matching upstream source tree containing src, tools, shells, messageDir and License. It is optional for normal builds. The upstream tests include filenames incompatible with Windows.

Build with Git, x64 CPython 3.14 including Tcl/Tk and the .NET Framework C# compiler. From a clean checkout run

```powershell
python build.py
```

The build runs engine, desktop and PowerShell checks from `tests/` against both distributions. It validates both packages before placing them in a revision-specific folder under `dist`. For a portable installation, unpack the ZIP and launch `Lmod.cmd`. Import the adjacent `Lmod.psm1` for PowerShell.

See [deployment instructions](DEPLOYMENT.md) for unattended setup, validation, rollback and offline builds. [Component notices](NOTICE.md) identify the runtime sources.

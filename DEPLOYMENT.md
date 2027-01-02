# Windows x64 deployment

This preview is intended for an internal pilot. The Windows port has its own version in VERSION. The embedded upstream module engine is Lmod 9.5.1.

## Choose the package

| Artifact | Deployment |
| --- | --- |
| *-setup.exe | Per-user installation, Start menu shortcut and Windows uninstall entry |
| *-portable.zip | Unzip into a fresh user-writable directory and run Lmod.cmd |
| SHA256SUMS.txt | SHA-256 digests for both artifacts |

Use Windows x64 with .NET Framework 4.8 and Windows PowerShell 5.1 for the tested configuration. The installer uses Windows Script Host to create its shortcut. PowerShell policy must allow local scripts and modules. The package includes its own Python, Tcl/Tk and Lua runtimes. It does not install compilers or scientific applications.

Obtain the digests through a trusted channel. A matching digest checks file integrity. It cannot authenticate an unsigned publisher. In the downloaded release directory, run

```powershell
Get-Content .\SHA256SUMS.txt | ForEach-Object {
    $hash, $name = $_ -split '  ', 2
    if ((Get-FileHash -LiteralPath $name -Algorithm SHA256 -ErrorAction Stop).Hash -ne $hash) {
        throw "Checksum mismatch for $name"
    }
}
```

## Managed installation

Run setup in the target user's context. For unattended installation in an interactive user's session, use

```powershell
$setup = Get-Item .\LmodWin-*-win-x64-setup.exe
$process = Start-Process -FilePath $setup.FullName -ArgumentList '/quiet' -Wait -PassThru -WindowStyle Hidden
if ($process.ExitCode -ne 0) { throw "Setup failed with exit code $($process.ExitCode)" }
```

Exit codes are 0 for success, 1 for a failed installation or an occupied destination, 2 for invalid arguments and 1602 for interactive cancellation. Setup also supports `/extract "C:\new directory"` to unpack without registration.

Keep site modules outside the application tree. Use trusted, access-controlled module folders. A modulefile can run code during discovery, display or loading. For a shared workstation, the portable package can be staged in separate version directories. Keep each runtime and its modulefiles together.

## Acceptance and rollback

1. On a clean Windows test account, install the selected build. Check release.json under %LOCALAPPDATA%\Programs\LmodWin for the revision.
2. Open the Start menu shortcut, load demo/1.0, open PowerShell and run lmod-demo. Run module purge and check that the demo command is gone. Test a representative site module and its dependencies.
3. Close the GUI and shells. Uninstall Lmod for Windows from Settings. Check that the shortcut and uninstall entry are gone and that external module trees remain intact.
4. Reinstall the prior verified package for rollback. The installer refuses in-place upgrades. Back up modified bundled examples first. Move any remaining custom files outside the destination before reinstalling. For portable deployments, switch the launcher back to the prior directory.

## Release engineering

Build on a clean x64 CPython 3.14 installation with Tcl/Tk and the .NET Framework C# compiler. The build packages the base interpreter's standard library and DLLs. Use a trusted unmodified interpreter. The tested version is 3.14.2. Git must be available and the working tree clean. Python downloads the exact wheel specified by requirements-build.txt on first build. To build disconnected, prepopulate build/wheels with that wheel and run python build.py --offline.

The build snapshots HEAD, compiles `installer/Setup.cs`, verifies installer extraction and portable contents, runs engine, hidden GUI and PowerShell checks on both copies, then places the artifacts under dist. Build workspaces are under build. Branch pushes, pull requests and manual runs upload the verified packages as the `LmodWin-x64` workflow artifact.

### Publishing a release

For a stable release, merge the intended VERSION into main. Open **Actions ? Windows packages ? Run workflow**, select **main**, check **Publish the version in VERSION from main after tests pass**, and run the workflow. The release job creates the tag on the tested commit and uploads the assets to [GitHub Releases](https://github.com/adnanzaih/lmod-win/releases). An existing tag blocks manual publication. Leave the box unchecked for a build only.

#### Alternative tag push for stable or candidate builds

Set `VERSION` to the target major.minor.patch number and merge the change into main. From the clean, reviewed commit, push a new tag. For example, with `0.1.0` in `VERSION`, publish the next release candidate with

```powershell
git tag -a v0.1.0-rc.2 -m "LmodWin 0.1.0 release candidate 2"
git push origin refs/tags/v0.1.0-rc.2
```

For the stable release, use `v0.1.0` in both commands and update the message. Increment `VERSION` for the next release cycle. Use a fresh tag for each published build.

The build rejects mismatched versions and accepts only `vX.Y.Z` or `vX.Y.Z-rc.N` with a positive candidate number. Candidates are marked as prereleases. To test one locally, run `python build.py --release-tag v0.1.0-rc.2`. The numeric assembly version stays at X.Y.Z.0. Package filenames, bundled VERSION, release.json and the installer product version include the candidate suffix.

The release job verifies the downloaded checksums and publishes the unsigned setup EXE, portable ZIP and SHA256SUMS.txt with generated notes. It uses the built-in GitHub token with contents write access limited to that job. Restrict creation of `v*` tags to trusted maintainers.

Before broader distribution, validate the registered install/uninstall cycle and site workloads on each supported Windows image, review redistribution notices and use the organization's Authenticode signing process. Sign the final installer before regenerating its digest and distributing it. Record the approved revision and retain the previous release for rollback.

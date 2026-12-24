# Bundled runtime

Lmod for Windows is an independent Windows adaptation of TACC Lmod. The Windows package version is separate from the upstream Lmod version.

| Component | Source or notice |
| --- | --- |
| Lmod 9.5.1 | TACC/Lmod commit 886f45a8828a90f4f41d5f3c3a81b3478e9fb6bf, MIT terms in vendor/License |
| Lua 5.4 via Lupa 2.9 | lupa/LICENSE.txt |
| CPython 3.14 and included libraries | LICENSE.txt from the base CPython installation |
| Tcl/Tk | Tcl/Tk distribution bundled with CPython, see tcl/tk8.6/license.terms |

The build also copies the Microsoft runtime DLLs distributed with CPython. See release.json for the exact Python version and source commit. The packaged interpreter is for Lmod and contains a subset of the Python distribution.

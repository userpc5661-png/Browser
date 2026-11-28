# Build Rust Browser 0.1.0 Alpha

Use Git, Python 3.11 or later, uv, and rustup. The Servo checkout selects Rust 1.99.1 via upstream `rust-toolchain.toml`. Use the exact revision's [Servo Book](https://github.com/servo/servo/tree/4e136d8ef31b7c4748fbfac606ca463f3efd7537/docs/book) and [Windows workflow](https://github.com/servo/servo/blob/4e136d8ef31b7c4748fbfac606ca463f3efd7537/.github/workflows/windows.yml) for platform dependencies. The release retains the default media, JavaScript, WebGL, and multiprocess build features.

## Linux x86-64

On Ubuntu, install the extra test tools with `sudo apt-get install -y libfontconfig-dev xvfb xauth xdotool`. Servo's bootstrap installs the engine dependencies. On Fedora use its dnf bootstrap. For Arch, follow the package instructions in the Servo Book.

```bash
git clone https://github.com/userpc5661-png/Browser.git
cd Browser
python3 scripts/prepare.py
cd .build/servo
./mach bootstrap --yes --skip-lints --skip-nextest
cd ../..
python3 scripts/build.py
.build/servo/target/release/servoshell https://example.com/
.build/servo/target/release/servoshell --private
python3 -m pip install pillow==12.2.0
xvfb-run -a python3 tests/smoke.py .build/servo/target/release/servoshell
xvfb-run -a python3 tests/native_linux.py .build/servo/target/release/servoshell
python3 scripts/package.py
```

Install Pillow in the Python environment for the smoke test. Install Xvfb and xauth before running the GUI smoke test on a machine without a display. End users need the Servo Linux runtime libraries, including EGL/OpenGL, fontconfig, libxkbcommon, libudev, and the GStreamer libraries and plugins. Run `ldd rust-browser` on the extracted executable to diagnose missing shared libraries. The archive has a desktop entry and an application icon. To install the desktop integration for the current user, put the executable on the application launcher's PATH and copy those files to `~/.local/share/applications` and `~/.local/share/icons/hicolor/scalable/apps`.

## Windows 10/11 x86-64

Install Visual Studio 2022 Build Tools with Desktop development with C++, the Windows SDK, LLVM/Clang 20.1, and WiX CLI 7.0.0 for packaging. Run in the x64 developer PowerShell if the toolchain is missing from PATH. Set `LIBCLANG_PATH` to the LLVM `bin` directory if bindgen cannot locate libclang.

```powershell
git clone https://github.com/userpc5661-png/Browser.git
Set-Location Browser
py -3 scripts/prepare.py
Set-Location .build/servo
.\mach fetch
.\mach bootstrap-gstreamer
Set-Location ../..
py -3 scripts/build.py
.\.build\servo\target\release\servoshell.exe https://example.com/
.\.build\servo\target\release\servoshell.exe --private
py -3 -m pip install pillow==12.2.0
py -3 tests/smoke.py .build/servo/target/release/servoshell.exe
py -3 scripts/package.py
```

Packaging produces a portable ZIP and an unsigned branded Windows setup EXE. The portable archive includes the runtime libraries collected by Servo packaging. Install the Microsoft Visual C++ 2015–2022 x64 Redistributable if the machine lacks the MSVC runtime. Keep libraries and resources next to the executable. Check SHA-256 with `Get-FileHash -Algorithm SHA256 .\dist\rust-browser-0.1.0-alpha-windows-x86_64.zip`.

## Configuration

Use the native browser menu for search, history, and cache settings. The default profile is `$XDG_CONFIG_HOME/rust-browser/default` on Linux, with `~/.config` as the base fallback. Windows uses `%APPDATA%\Rust Browser`. An explicit `--config-dir` selects an independent profile. Close the browser before editing its configuration.

Place a UTF-8 `block-domains.txt` in the profile directory with one hostname per line and optional `#` comments. Restart to load the list. Matching is case-normalized and includes subdomains. Configure an optional disk HTTP cache by setting Servo's `network_http_disk_cache` preference to an absolute database filename in `prefs.json`. The selected cache profile caps that cache. The disk cache is off by default.

To test the browser profile on its own, run `cargo +1.99.1 test --locked --manifest-path tests/profile/Cargo.toml`.

# Benchmarks

Install `psutil==7.2.2` in a Python environment. Close unrelated workloads and run on the same machine, display configuration, and power settings for every browser.

```bash
python3 benchmarks/benchmark.py .build/servo/target/release/servoshell --output benchmarks/linux.json
python3 benchmarks/benchmark.py .build/servo/target/release/servoshell --public-sites --chrome-driver /path/to/chromedriver --firefox-driver /path/to/geckodriver --output benchmarks/compare.json
```

```powershell
py -3 benchmarks/benchmark.py .build/servo/target/release/servoshell.exe --chrome-driver C:/tools/chromedriver.exe --firefox-driver C:/tools/geckodriver.exe --edge-driver C:/tools/msedgedriver.exe --output benchmarks/windows.json
```

The supplied drivers must match the installed browser versions. Headless runs require `--headless` and should be compared separately from headed runs. Servo WebDriver opens new top-level contexts in separate windows. The five- and ten-context measurements therefore do not represent native ServoShell tab-strip overhead.

- The first launch has a new profile. OS caches are left intact. The next three launches reuse that profile. Reports include the individual runs and their warm median.
- Startup runs from process launch to completion of a WebDriver navigation to `about:blank`. It includes driver and automation setup. This endpoint is different from first native UI paint.
- Linux samples proportional set size (PSS) across the process tree. Windows samples unique set size (USS), which excludes shared working-set pages. These two memory measurements cannot be treated as equivalent. The comparison driver process itself is excluded from memory and CPU totals.
- CPU is percent of one logical core during the sample window. Churned processes can cause undercounting. Sampled peak memory can miss short spikes. GPU memory is outside the process-tree measure.
- The script records browser-reported First Contentful Paint when available and samples frame intervals while scrolling the local fixture. Headless frame intervals do not validate physical display refresh. Public-site checks expose load latency, final URL, and title. Functional site compatibility requires a manual or site-specific test.
- Native tab restore latency and true background-tab CPU for Servo require shell and compositor instrumentation. Those values remain unmeasured.

## Single-window RAM comparison

Run the native sampler on the same desktop with a previous binary as the baseline. Keep each executable with its own runtime resources. The sampler opens one normal window per fresh profile, compares Balanced and Ultra Lite, and waits for the local fixture's JavaScript to run before taking the page sample. It retains individual samples and reports their median. On Linux, prefix the command with `xvfb-run -a` to reproduce a software-rendered X11 CI run.

```bash
python3 benchmarks/native_memory.py .build/servo/target/release/servoshell --baseline /path/to/extracted/rust-browser --output benchmarks/native-linux.json
```

```powershell
py -3 benchmarks/native_memory.py .build/servo/target/release/servoshell.exe --baseline C:/path/to/extracted/rust-browser.exe --output benchmarks/native-windows.json
```

On Linux, use `xdotool` under an isolated X11 display to measure one, five, and ten real tabs. The script also measures three seconds after closing nine tabs and checks the saved session against the intended tab sequence.

```bash
xvfb-run -a python3 benchmarks/native_tabs_linux.py /path/to/rust-browser --output benchmarks/native-tabs-linux.json
```

## Recorded Linux upstream run

[Local benchmark](benchmarks/servo-0.8.0-linux-headless.json), [compiled baseline smoke checks](benchmarks/servo-0.8.0-linux-smoke.json), and [public-site navigation samples](benchmarks/servo-0.8.0-linux-public-sites.json) were collected using the verified official Servo 0.8.0 binary. The public landing-page run reached Example, Wikipedia, Google, GitHub, Reddit, ChatGPT, and Instagram. YouTube returned a browser error page. This observation does not establish which network or engine behavior caused the failure.

The [X11 baseline](benchmarks/servo-0.8.0-linux-x11.json) ran the same official binary in a headed Xvfb session. The managed machine limits the process group to two CPU equivalents and can share CPU between measurements and build activity. It reached 283.55 MiB idle PSS and 296.10 MiB with one fixture context, compared with 107.54 MiB and 134.14 MiB headless. The two runs have different display and process conditions. The [X11 smoke report](benchmarks/servo-0.8.0-linux-x11-smoke.json) includes a captured rendered-pixel check. Chrome, Firefox, and Edge were unavailable as matching browser and driver pairs in the execution environment.

## First compiled Rust Browser development build

The Linux X11 CI run on `f8ecf15` measured median idle PSS of 346.78 MiB and 392.57 MiB with one local page. Idle CPU was below the sample's detection resolution. The median warm WebDriver startup was 232.09 ms. A first-profile launch took 225.92 ms. The memory results exceed the engineering targets. This build preceded the dependency security backports. It is useful for evaluating this development snapshot. [Raw benchmark](benchmarks/rust-browser-f8ecf15-linux-ci-benchmark.json) · [Smoke report](benchmarks/rust-browser-f8ecf15-linux-ci-smoke.json) · [CI run](https://github.com/userpc5661-png/Browser/actions/runs/46107253869)

## Audited Linux build

Commit `76d879c` measured 347.16 MiB idle PSS, 392.79 MiB with one fixture context, 428.04 MiB with five, and 461.69 MiB with ten. The sampled peak was 461.69 MiB. Idle CPU fell below the sampler's detection resolution. Startup to WebDriver navigation completion was 256.57 ms on the first profile launch and 262.71 ms in the warm median. Local navigation took a median 21.16 ms with a reported median FCP of 49.69 ms. [Raw CI measurements](benchmarks/rust-browser-76d879c-linux-ci-benchmark.json)

The product reached the public landing pages for Example, Wikipedia, Google, GitHub, Reddit, ChatGPT, and Instagram. YouTube returned a connection error. Playback and functional compatibility remain untested. [Product site checks](benchmarks/rust-browser-76d879c-linux-public-sites.json)

## Linux memory attribution

Run `xvfb-run -a python3 benchmarks/linux_memory_profile.py /path/to/rust-browser` to sample the primary browser process's idle PSS under the same display environment. In the first development snapshot on Debian 13, headed idle PSS was 325.93 MiB and headless idle PSS was 161.12 MiB. Anonymous pages grew from 70.36 MiB to 209.64 MiB. File-backed and shared mappings also grew. The result points to anonymous allocations as the largest part of the headed increase. It does not identify the allocating subsystem. [Raw profile](benchmarks/rust-browser-f8ecf15-linux-memory-profile.json)

## Cross-platform release candidate

[Linux report](benchmarks/rust-browser-aab3636-linux-benchmark.json) and [Windows report](benchmarks/rust-browser-aab3636-windows-benchmark.json) record the CI build of `aab3636`. Warm medians were 306.55 ms and 333.27 ms, respectively. Idle memory was 345.70 MiB PSS on Linux and 150.36 MiB USS on Windows. With one fixture context, memory was 391.48 MiB PSS and 172.93 MiB USS. The OS memory metrics use different accounting. Both recorded results exceeded the RAM targets.

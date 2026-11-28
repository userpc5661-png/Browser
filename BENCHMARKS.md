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

## Recorded Linux upstream run

[Local benchmark](benchmarks/servo-0.8.0-linux-headless.json), [compiled baseline smoke checks](benchmarks/servo-0.8.0-linux-smoke.json), and [public-site navigation samples](benchmarks/servo-0.8.0-linux-public-sites.json) were collected using the verified official Servo 0.8.0 binary. The public landing-page run reached Example, Wikipedia, Google, GitHub, Reddit, ChatGPT, and Instagram. YouTube returned a browser error page. This observation does not establish which network or engine behavior caused the failure.

The [X11 baseline](benchmarks/servo-0.8.0-linux-x11.json) ran the same official binary in a headed Xvfb session. The managed machine limits the process group to two CPU equivalents and can share CPU between measurements and build activity. It reached 283.55 MiB idle PSS and 296.10 MiB with one fixture context, compared with 107.54 MiB and 134.14 MiB headless. The two runs have different display and process conditions. The [X11 smoke report](benchmarks/servo-0.8.0-linux-x11-smoke.json) includes a captured rendered-pixel check. Chrome, Firefox, and Edge were unavailable as matching browser and driver pairs in the execution environment.

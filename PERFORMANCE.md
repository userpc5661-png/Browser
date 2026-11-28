# Performance

The engineering targets are idle memory below 60 MB, memory below 100 MB on a simple page, idle CPU below 1% of one logical core, and warm startup below one second. Refresh rates up to 144 Hz require a compatible compositor, driver, display, and engine behavior. Product measurements are recorded independently from official Servo baselines.

| Cache policy | In-memory HTTP target | Optional disk HTTP target |
|---|---:|---:|
| Performance | 5,000 KiB | 100 MiB |
| Balanced | 3,000 KiB | 32 MiB |
| Ultra Lite | 1,000 KiB | 4 MiB |

These are eviction budgets for Servo's HTTP caches. They place no limit on the JavaScript heap, textures, temporary allocations, operating-system buffers, or live tab state. Background WebViews use Servo's visibility-based throttling in every mode. The alpha avoids automatic discarding because restoration must preserve or warn about unsaved state. The native loop remains event driven and the new-tab page uses bundled resources.

Release builds request thin LTO. PGO, renderer and allocator profiling, image-cache changes, refresh-rate validation, and per-tab memory attribution require measurements on the product build.

## Baseline dependency and binary sizes

The resolved Linux x86-64 ServoShell release graph contains 786 unique packages including the shell, counting normal dependency edges. The same graph includes both the rendering stack and default media support. This is an inventory of the locked graph, not a measurement of bytes retained by the linker. The official Servo Linux executable is 135,487,360 bytes before compression. Its release archive is 49,428,700 bytes. Product binary size and symbol-level size contributors are measured separately when the product build is available.

## Measured executable-size experiment

On the audited Linux build, `strip --strip-unneeded` reduced a test copy from 211,745,800 to 158,040,368 bytes, a 25.4% reduction. The copy passed all seven smoke checks. In the same machine's X11 test, median idle PSS was 326.07 MiB for the original and 327.07 MiB for the stripped copy. Symbol removal reduces distribution size. It did not reduce idle RAM in this test. The published package retains its original checksum and symbols. [Raw experiment](benchmarks/rust-browser-76d879c-linux-strip-experiment.json)

## On-demand memory report

Open **Memory report** in the browser menu to inspect Servo process reports. It shows engine heap categories and available operating-system memory counters. The Linux report converts the kernel's KiB PSS counter to bytes before formatting. Use the benchmark sampler for CPU and comparable whole-process-tree totals.

## Single-window RAM follow-up

A direct measurement of the published Linux alpha on Debian 13/Xvfb found 230.69 MiB idle PSS and 269.99 MiB with a simple page in one native window and no WebDriver. The earlier automation measurements included extra browsing contexts. The single-window results still exceed both memory goals. A smaller 800×600 window measured 226.78 and 264.86 MiB. The allocator and Mesa tweaks tested in the same sweep moved the medians only slightly. [Raw measurements](benchmarks/alpha-linux-native-ram-sweep.json)

On the same Linux machine, three direct headless launches used a median of 154.50 MiB idle and 212.69 MiB with the local page. The paired headed medians were 230.72 and 268.93 MiB. An idle headed `/proc/<pid>/smaps` sample attributed about 70 MiB PSS to the executable mapping and 40 MiB to LLVM, which Mesa uses for software rendering on this host. The largest remaining groups were anonymous mappings and the process heap. These figures apply to this software-rendered environment. Test on a GPU-backed desktop before extrapolating them to everyday Linux use.

The official Servo 0.8.0 binary used 209.10 MiB idle and 244.90 MiB with the page on the same host. The published Rust Browser measured 230.74 and 268.19 MiB in the interleaved comparison. The official build uses its own release settings and predates the product's dependency backports, so the difference cannot be attributed solely to the browser shell. [Official-build comparison](benchmarks/alpha-linux-native-upstream-comparison.json)

The development build requests size-oriented Rust code generation while keeping thin LTO. Ultra Lite uses smaller WebRender shared texture atlases with the same maximum resource support. This can trade more atlas pages and cache churn for a smaller allocation per atlas. The comparison job measures the published binary, a Balanced candidate, and an Ultra Lite candidate on the same runner. It uses normal headed windows and fresh profiles.

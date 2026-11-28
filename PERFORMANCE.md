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

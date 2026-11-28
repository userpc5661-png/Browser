# Performance

The engineering targets are idle memory below 60 MB, memory below 100 MB on a simple page, idle CPU below 1% of one logical core, and warm startup below one second. Refresh rates up to 144 Hz require a compatible compositor, driver, display, and engine behavior. Product measurements are recorded independently from official Servo baselines.

| Cache policy | In-memory HTTP target | Optional disk HTTP target |
|---|---:|---:|
| Performance | 5,000 KiB | 100 MiB |
| Balanced | 3,000 KiB | 32 MiB |
| Ultra Lite | 1,000 KiB | 4 MiB |

These are eviction budgets for Servo's HTTP caches. They place no limit on the JavaScript heap, textures, temporary allocations, operating-system buffers, or live tab state. Background WebViews use Servo's visibility-based throttling in every mode. The alpha avoids automatic discarding because restoration must preserve or warn about unsaved state. The native loop remains event driven and the new-tab page uses bundled resources.

Release builds request thin LTO. PGO, renderer and allocator profiling, image-cache changes, refresh-rate validation, and per-tab memory attribution require measurements on the product build.

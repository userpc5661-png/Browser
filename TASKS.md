# Priorities

## P0 · release gate

- [ ] Verify native navigation, launch responsiveness, and filtering in stability packages. Retest the public landing pages separately from interactive feature compatibility.
- [x] Verify single-window RAM in the optimized build on Windows and Linux.
- [ ] Meet the 60 MB idle and 100 MB simple-page RAM targets. Both measured builds exceed them.
- [x] Confirm upstream Servo revision and official Linux baseline.
- [x] Implement native shell overlay and run browser-profile unit tests.
- [x] Compile, package, and smoke-test the audited browser on Linux.
- [x] Compile, package, and smoke-test the audited browser on Windows.
- [x] Pass RustSec and Cargo Deny checks on the audited lockfile.
- [ ] Review distribution notices and operating-system library advisories independently.
- [x] Launch the extracted Linux package and verify its published checksum.
- [x] Verify Windows packaging and publish the cross-platform prerelease.

## P1 · early browser functionality

- [ ] Benchmark application startup, memory, CPU, and page loads on both platforms.
- [ ] Test native tab actions, settings, private browsing, and session restore with GUI input.
- [ ] Add safe download flow, find in page, persisted permission decisions, and cookie controls.
- [ ] Validate Arabic text shaping, keyboard entry, and RTL toolbar layout.
- [ ] Verify sandbox and process policy for each platform.

## P2 · performance and distribution

- [ ] Benchmark deferred allocator reclamation after closing tabs while measuring interaction latency and background CPU.
- [ ] Compare GPU-backed and software-rendered RAM and attribute resident executable pages before changing engine defaults.
- [ ] Profile hot paths and image/cache usage on representative hardware.
- [ ] Implement safe tab discard and restoration with explicit unsaved-state handling.
- [ ] Add resource monitor, background CPU instrumentation, and high-refresh testing.
- [ ] Package signed Windows installation and appropriate Linux distribution formats.

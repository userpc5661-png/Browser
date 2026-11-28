# Priorities

## P0 · release gate

- [x] Confirm upstream Servo revision and official Linux baseline.
- [x] Implement native shell overlay and run browser-profile unit tests.
- [ ] Compile and smoke-test the modified browser on Linux and Windows.
- [ ] Review RustSec, Cargo Deny, runtime libraries, and distribution notices.
- [ ] Verify package contents, launch extracted binaries, and publish checksummed artifacts.

## P1 · early browser functionality

- [ ] Benchmark application startup, memory, CPU, and page loads on both platforms.
- [ ] Test native tab actions, settings, private browsing, and session restore with GUI input.
- [ ] Add safe download flow, find in page, persisted permission decisions, and cookie controls.
- [ ] Validate Arabic text shaping, keyboard entry, and RTL toolbar layout.
- [ ] Verify sandbox and process policy for each platform.

## P2 · performance and distribution

- [ ] Profile hot paths and image/cache usage on representative hardware.
- [ ] Implement safe tab discard and restoration with explicit unsaved-state handling.
- [ ] Add resource monitor, background CPU instrumentation, and high-refresh testing.
- [ ] Package signed Windows installation and appropriate Linux distribution formats.

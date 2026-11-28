# Progress

## 2026-11-28

- Inspected the empty GitHub repository and the Debian 13 x86-64 environment.
- Reviewed the upstream desktop shell, embedding APIs, build workflows, and storage paths. Pinned Servo v0.8.0 at `4e136d8ef31b7c4748fbfac606ca463f3efd7537`.
- Verified the SHA-256 of the official Linux release archive and confirmed its engine version. Ran headless fixture smoke tests on the upstream executable covering navigation, CSS, JavaScript, cookies, and opening and closing a WebDriver context.
- Implemented the desktop overlay and built its standalone profile test crate. Linux passed all three unit tests covering profile round-trip and concurrent writer behavior, URL sanitization, and hostname matching.
- Added source preparation, native build and packaging commands, Windows and Linux jobs, dependency checks, and benchmark tooling. Product build and package validation remain in progress.

- Pushed the desktop overlay and CI to [rust-browser-alpha](https://github.com/userpc5661-png/Browser/tree/rust-browser-alpha). The first CI run found a Windows patch preparation error, a format mismatch, and six RustSec findings in the upstream workspace lockfile. Cargo Deny accepted the workspace license policy. The release job remains gated on the audit.
- Recorded three warm iterations and a first-profile launch for the official Linux upstream baseline. The headless run measured 107.54 MiB idle PSS, 134.14 MiB on the local fixture, 0.50% of one core idle, and 370.05 ms warm WebDriver startup. These measurements apply to upstream Servo, before the Rust Browser changes.

- Linux `cargo check` completed successfully with Servo's `default_base` features before the dependency backports. It does not produce a linked executable.
- Traced the repeated Windows source-preparation failure to patch line endings. The preparation script now feeds LF bytes to Git on all platforms, with an LF checkout attribute for the patch.
- Resolved audited dependency updates in the lockfile. This removes WebDriver's unused cookie 0.16 dependency, upgrades the SQLite binder to use the patched SQLite release, and ports Servo's upstream RSA fix. These changes await the new CI scan and build verification.

- Local Linux `cargo check` completed with the audited lockfile using the upstream `default_base` feature set. Clippy also completed. It reported that file locking requires Rust 1.89 while the upstream workspace metadata still declares 1.88. The project builds with the pinned toolchain 1.99.1.
- CI on the audited branch passed unit tests, formatting, lint, dependency scanning, and Cargo Deny's license check. The dependency audit reported 13 nonblocking warnings.
- Ran all six official Servo baseline checks on Linux in both headless and X11 modes. Captured renderer output, profile-neutral benchmark data, and public landing-page observations under `benchmarks/`.
- Added a distinct Windows installer identity, staged portable-binary launch verification, and checksums for each package. The Linux and Windows release jobs reached native compilation.
- Corrected the no-argument launcher to open the bundled New Tab page. The native GUI test now starts without a URL and verifies offline startup before entering the fixture address. ServoShell's minimum-version metadata now reflects its file-locking API.

- GitHub's first Linux release job linked and packaged the browser from commit `f8ecf15`. The job passed its original smoke suite and generated a benchmark report. The linked snapshot predates the later RustSec backports. A subsequent Linux job exposed a persistence-control test failure because WebDriver Delete Session does not shut down Servo. The harness now calls Servo's shutdown endpoint. The regular-cookie persistence control and cookie clearing passed on the upstream executable with graceful shutdown.

- Local Linux `cargo check --locked -p servoshell` passed with all default features, including GStreamer, on the offline-start revision.
- Independently downloaded and verified both the initial Linux portable archive and the audited archive from `76d879c`. The audited archive returned the expected version and passed seven rendering, navigation, and privacy tests after extraction. The same revision passed five native X11 tests in GitHub Actions. Its verified portable archive has SHA-256 `641a5ef1467618a5c520ecc11da14a938b611f89e4019f707b46694f0dc10bb8`.
- Added audited Linux benchmark, native test, smoke, and public-site records. Profiling the first Linux product snapshot showed that anonymous memory accounts for most of the headed-to-headless difference. The memory targets remain unmet.

- Verified an experimental Linux symbol-stripped copy against all seven smoke checks. The executable was 25.4% smaller and showed no idle-memory improvement. The CI package retains its original checksum and symbols.

- A loopback HTTPS test on the audited binary confirmed default rejection of an untrusted certificate. It also exposed an upstream temporary exception control in the error page. The new revision removes that UI and its network handler. A CI regression test uses a trusted local control to verify the fixture and expects the product to reject the untrusted connection without an override.

- The first fully compiled Windows job reached Cargo's optimized release completion. Python then failed to write Unicode output to the runner's cp1252 console, so the job stopped before smoke testing or packaging. The build wrapper now emits UTF-8 and writes each line to the build log before mirroring it to the console.
- The audited Linux product decoded and played a local VP8 WebM using GStreamer. YouTube's public landing page failed with a connection error in this environment.

- Confirmed that Servo's built-in memory report generates live heap and process measurements. Its Linux PSS counter was scaled incorrectly. Corrected the KiB conversion and added access to the report from the native menu.

- Commit `aab3636` passed native Windows and Linux release builds, smoke tests, and packaging in [CI](https://github.com/userpc5661-png/Browser/actions/runs/46110984336). Linux also passed offline startup, native tab and profile tests, strict TLS rejection, and the kernel-backed PSS check. The Windows job produced a portable ZIP and an unsigned setup EXE.
- Published [Rust Browser 0.1.0 Alpha](https://github.com/userpc5661-png/Browser/releases/tag/v0.1.0-alpha) from the verified `aab3636` build. The release includes the Linux tarball, Windows portable ZIP, unsigned Windows setup EXE, and a verified SHA-256 checksum for each.
- Memory follow-up reproduced 230.69 MiB idle and 269.99 MiB with a simple page on the published Linux alpha in one native X11 window without automation. Reducing worker counts or testing allocator tuning had little effect. Added a size-oriented release candidate and smaller WebRender texture atlases for Ultra Lite. CI measures both candidate modes next to the published binary on the same host and reruns real pixel and navigation tests.
- Compared the released alpha with official Servo 0.8.0 in normal Linux windows on the same host. Servo used 209.10 MiB PSS idle and 244.90 MiB on the local page. Alpha's mapped executable and software-rendering LLVM library accounted for about 70 and 40 MiB PSS respectively in an idle sample. Documented how to reproduce the single-window measurement and marked both engineering targets as outstanding.
- Linux CI built and packaged commit `01242e0`, and the downloaded archive matched its SHA-256. Ultra Lite used 229.01 MiB idle and 253.52 MiB with the fixture, compared with 249.32 and 288.47 MiB on the published binary on the same runner. Both renderer smoke suites and the native tab, TLS, and memory-report checks passed. The original memory targets remain open.
- Reproduced the reduction with both extracted packages on Debian and measured one, five, and ten real tabs. Ten tabs used 314.55 MiB in the candidate Ultra Lite mode versus 345.96 MiB in published Balanced. Closing nine tabs left the candidate at 306.09 MiB after three seconds. Capping Servo's back/forward cache at two entries saved less than 1 MiB in a short navigation benchmark and triggered reloads on older pages. The candidate retains existing back/forward behavior.
- On the downloaded Linux candidate, glibc's process-local trim threshold reduced median PSS after closing nine tabs from 306.09 to 274.41 MiB. Collected the allocator and navigation samples, retained the existing defaults, and added a task to test reclaiming memory after tab cleanup.
- Windows CI compiled and packaged the candidate, and both compiled renderer smoke suites passed. The native comparison was skipped because Git Bash interpreted the published Windows checksum's CRLF ending as part of the archive name. Packaging now emits LF on both platforms and benchmark verification accepts either line ending while still checking the package name and SHA-256 digest.
- The Windows recheck ran both verified ZIPs without recompiling Servo. All three package checksums passed. Ultra Lite measured 142.94 MiB idle USS and 158.07 MiB with the fixture, compared with 145.27 and 160.42 MiB for published Balanced. Both builds remained above the target. The existing prerelease and the new GitHub Actions test packages are available separately.

## Stability follow-up

- Reproduced a published-build failure in a native window. A directly visited host on the configured blocking list lost its own script even though the page itself loaded. Moved the domain check to Servo's network path, exempted same-origin subresources and top-level documents, and kept cross-origin tracker blocking. This avoids waiting for the UI event loop on each fetch.
- Tightened address-bar detection for search input with slashes, bare loopback addresses and explicit URLs. Added a native fixture that checks first-party scripts, tracker blocking and switching to a responsive tab while another page waits indefinitely for a server response. Cross-platform build verification is pending.

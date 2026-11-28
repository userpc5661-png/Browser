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

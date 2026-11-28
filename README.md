# Rust Browser · 0.1.0 Alpha

A native Rust desktop browser based on the official Servo engine and ServoShell's egui and winit interface. It uses SpiderMonkey for JavaScript and Servo's rendering pipeline.

The product source is a small overlay on [Servo 0.8.0](https://github.com/servo/servo/releases/tag/v0.8.0), pinned by full commit in [servo-revision.txt](servo-revision.txt). Windows and Linux x86-64 are the target platforms.

The published alpha exceeds its memory targets. A single normal window on the Linux software-rendered test host used 230.69 MiB idle PSS and 269.99 MiB with a simple page. [Performance results](PERFORMANCE.md)

- [Build and run](BUILD.md)
- [Verify build status and obtain artifacts](https://github.com/userpc5661-png/Browser/actions)
- [Architecture](ARCHITECTURE.md)
- [Security and reporting](SECURITY.md)
- [Performance targets](PERFORMANCE.md) and [benchmark instructions](BENCHMARKS.md)
- [Limitations](LIMITATIONS.md), [progress](PROGRESS.md), and [priorities](TASKS.md)

Use Ctrl+L to focus the address bar, Ctrl+T to open a tab, Ctrl+W to close it, and Ctrl+Shift+T to reopen the most recently closed HTTP(S) page. The tab context menu duplicates or moves a tab. F11 toggles browser fullscreen.

The release workflow publishes a prerelease only after the tagged Windows and Linux jobs have built and tested both packages. See [Releases](https://github.com/userpc5661-png/Browser/releases).

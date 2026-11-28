# Limitations in 0.1.0 Alpha

- Acceptance requires independently generated and tested Windows and Linux packages. Build and verification status appear in [PROGRESS.md](PROGRESS.md).
- English UI labels are implemented. Arabic translation, bidirectional toolbar layout, and Arabic text-input verification are pending.
- History and bookmarks are a bounded URL list. Session restore opens saved HTTP(S) URLs into the current window on request. It does not restore window grouping, scroll state, form data, or back/forward entries. Reopening a closed tab also starts a fresh navigation.
- Download management and safe handling of attachment or download-attribute workflows, find in page, a browser-level stop button, persistent site permission controls, and per-site cookie deletion need upstream APIs or additional integration.
- Upstream error rendering and prompts vary by platform and content. The HTTP(S) toolbar label conveys the URL scheme. It does not assert certificate status or absence of mixed content.
- The three memory modes size HTTP caches. On the development branch, Ultra Lite also uses smaller shared texture atlases. Timed suspension, unload protection, tab discarding, foreground-aware throttling, a live CPU and tab-state monitor, and explicit browser-wide memory limits are pending.
- Windows ZIP, an unsigned Windows setup EXE, and Linux tarball are the packaging targets. Installer signing, AppImage, DEB, and RPM remain open.
- Current compatibility follows the pinned Servo release. Modern application sites may require APIs outside its stable preferences. Check [BENCHMARKS.md](BENCHMARKS.md) for the distinction between navigation and functional compatibility.

# Architecture

The build fetches one full Servo commit and applies a checked patch plus an additive Rust module. Servo's workspace manifests, event loop, WebRender compositor, SpiderMonkey integration, and platform code remain upstream. The dependency lock carries targeted security backports. The overlay changes the shell's controls, profile, URL search encoding, branded new-tab resource, and handling of temporary HTTP cache storage.

## Desktop shell and embedding

ServoShell integrates Servo's embeddable `ServoBuilder`, `WebView`, `WebViewDelegate`, and rendering contexts with winit, egui, and AccessKit. Reusing that integration keeps window focus, IME, device-pixel conversions, event wakeups, rendering, and permission dialogs in the same native stack. A separate embedding layer would have to reimplement these behaviors and track upstream API changes.

Each tab wraps a Servo WebView. The tab strip changes display order in the shell and switches the active WebView using Servo's show and hide APIs. Servo throttles hidden pipelines. Duplicate and session restore create new navigations. The shell removes GPU favicon textures after tabs close. One bundled HTML resource implements the new-tab page.

## Profiles

A versioned, size-bounded JSON file stores search preferences, cache policy, bookmarks, history, recent tabs, and saved session URLs. File locks prevent concurrent shell writers. Saves write a temporary file and atomically replace the snapshot. History is buffered in memory until a profile save or ordinary shutdown. HTTP/HTTPS URLs are stripped of user info and fragments before storage. Servo manages cookies and other website storage independently.

Private browsing launches another copy of the executable with no regular Servo storage directory and no shell profile writer. The shell suppresses a disk HTTP cache for temporary storage. The WebView resource delegate applies a bounded domain list to non-document requests.

## Evaluated filtering library

[adblock-rust](https://github.com/brave/adblock-rust) is MPL-2.0 and supports ABP-style request rules, cosmetic rules, an optional public-suffix resolver, and a single-thread matching optimization. Servo's request hook exposes the destination and referrer needed for network rule matching. The alpha uses bounded hostname matching to keep the native resource callback small and to avoid adding another domain resolver. ABP compatibility, cosmetic filtering, and large production lists require dedicated integration and measured request latency.

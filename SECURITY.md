# Security

Rust Browser is experimental. Avoid using it for sensitive accounts or data. Report suspected vulnerabilities privately via GitHub Security Advisories when private reporting is available. Report upstream Servo issues using [Servo's security policy](https://github.com/servo/servo/security/policy).

- HTTPS uses Servo's certificate validation. The application omits ServoShell's certificate-ignore command-line option and removes the temporary certificate exception from the error page and its network handler. The toolbar's HTTP and HTTPS labels identify the address scheme.
- Private windows start an independent process without a regular profile directory. New Linux browser profile directories use owner-only permissions. Servo may create OS temporary storage for website APIs. A crash or forced termination can leave temporary files. Private browsing does not hide requests from websites, the network, or the operating system.
- The default blocker matches a small hostname list and optional local entries. It cancels matching resource requests with Servo's interception API. Main-document navigations are excluded. Filter syntax is a hostname per line, with no remote list updater or cosmetic filtering.
- HTTP authentication credentials stay in memory for the life of the process. The browser does not load or write Servo's plaintext authentication cache.
- Upstream permission prompts are used when implemented. The browser menu can clear all cookies in the current process. Persistent per-site permission rules and per-site cookie controls are pending.
- The default process configuration follows ServoShell. A process boundary or sandbox must be verified per platform before relying on it. Site isolation and production-grade sandbox guarantees have not been established.
- CI runs RustSec and Cargo Deny against the pinned Servo workspace. Platform libraries require their own advisory review. Bibliography and license obligations are listed in [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES).

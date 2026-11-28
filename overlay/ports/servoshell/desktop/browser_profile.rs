/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

use std::fs::{self, File, OpenOptions};
use std::io::{self, Read, Write};
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use serde_json::{Value, json};
use url::Url;

const MAX_HISTORY: usize = 500;
const MAX_BOOKMARKS: usize = 200;
const MAX_RECENT: usize = 20;
const MAX_SESSION: usize = 50;
const MAX_URL_BYTES: usize = 4096;
const MAX_PROFILE_BYTES: u64 = 8 * 1024 * 1024;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) enum PerformanceMode {
    Performance,
    #[default]
    Balanced,
    UltraLite,
}

impl PerformanceMode {
    pub(crate) const ALL: [Self; 3] = [Self::Performance, Self::Balanced, Self::UltraLite];

    pub(crate) fn label(self) -> &'static str {
        match self {
            Self::Performance => "Performance",
            Self::Balanced => "Balanced",
            Self::UltraLite => "Ultra Lite",
        }
    }

    /// Disk bytes and in-memory KiB. Servo handles eviction.
    pub(crate) fn cache_limits(self) -> (u64, u64) {
        match self {
            Self::Performance => (100 * 1024 * 1024, 5000),
            Self::Balanced => (32 * 1024 * 1024, 3000),
            Self::UltraLite => (4 * 1024 * 1024, 1000),
        }
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) enum SearchEngine {
    #[default]
    DuckDuckGo,
    Google,
    Bing,
}

impl SearchEngine {
    pub(crate) const ALL: [Self; 3] = [Self::DuckDuckGo, Self::Google, Self::Bing];

    pub(crate) fn label(self) -> &'static str {
        match self {
            Self::DuckDuckGo => "DuckDuckGo",
            Self::Google => "Google",
            Self::Bing => "Bing",
        }
    }

    pub(crate) fn template(self) -> &'static str {
        match self {
            Self::DuckDuckGo => "https://duckduckgo.com/html/?q=%s",
            Self::Google => "https://www.google.com/search?q=%s",
            Self::Bing => "https://www.bing.com/search?q=%s",
        }
    }
}

#[derive(Default)]
pub(crate) struct BrowserProfile {
    path: PathBuf,
    // The OS releases the lock when this file or the process closes.
    lock: Option<File>,
    pub(crate) issue: Option<String>,
    pub(crate) mode: PerformanceMode,
    pub(crate) blocker: DomainBlocker,
    pub(crate) search: SearchEngine,
    pub(crate) history: Vec<String>,
    pub(crate) bookmarks: Vec<String>,
    pub(crate) recent: Vec<String>,
    pub(crate) session: Vec<String>,
}

fn read_profile(path: &Path) -> io::Result<Value> {
    let mut raw = Vec::new();
    File::open(path)?
        .take(MAX_PROFILE_BYTES + 1)
        .read_to_end(&mut raw)?;
    if raw.len() as u64 > MAX_PROFILE_BYTES {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "Profile is too large",
        ));
    }
    let data: Value = serde_json::from_slice(&raw)?;
    if data["version"].as_u64() != Some(1) {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "Unsupported profile format",
        ));
    }
    Ok(data)
}

impl BrowserProfile {
    pub(crate) fn open(directory: &Path) -> Self {
        let path = directory.join("browser-profile.json");
        let lock = OpenOptions::new()
            .write(true)
            .create(true)
            .truncate(false)
            .open(directory.join("browser-profile.lock"))
            .and_then(|file| {
                file.try_lock()?;
                Ok(file)
            });
        let mut profile = Self {
            path,
            ..Self::default()
        };
        match lock {
            Ok(file) => profile.lock = Some(file),
            Err(error) => profile.issue = Some(format!("Profile is read-only. {error}")),
        }
        match read_profile(&profile.path) {
            Ok(data) => {
                profile.mode = PerformanceMode::ALL
                    .into_iter()
                    .find(|mode| data["mode"].as_str() == Some(mode.label()))
                    .unwrap_or_default();
                profile.search = SearchEngine::ALL
                    .into_iter()
                    .find(|search| data["search"].as_str() == Some(search.label()))
                    .unwrap_or_default();
                let disabled = data["blocking_disabled"].as_bool().unwrap_or(false);
                profile.blocker.set_enabled(!disabled);
                profile.history = read_urls(&data["history"], MAX_HISTORY);
                profile.bookmarks = read_urls(&data["bookmarks"], MAX_BOOKMARKS);
                profile.recent = read_urls(&data["recent"], MAX_RECENT);
                profile.session = read_urls(&data["session"], MAX_SESSION);
            },
            Err(error) if error.kind() == io::ErrorKind::NotFound => (),
            Err(error) => {
                profile.issue = Some(format!("Profile could not be loaded. {error}"));
                profile.lock = None;
            },
        }
        match File::open(directory.join("block-domains.txt")) {
            Ok(file) => {
                let mut domains = String::new();
                match file.take(256 * 1024 + 1).read_to_string(&mut domains) {
                    Ok(bytes) if bytes <= 256 * 1024 => {
                        let mut blocked_domains: Vec<_> = domains
                            .lines()
                            .map(|line| line.split('#').next().unwrap_or_default().trim())
                            .filter(|line| !line.is_empty())
                            .filter_map(|line| match url::Host::parse(line).ok()? {
                                url::Host::Domain(host) if host.contains('.') => Some(host),
                                _ => None,
                            })
                            .collect();
                        blocked_domains.sort_unstable();
                        blocked_domains.dedup();
                        profile.blocker.domains = blocked_domains.into();
                    },
                    _ => log::warn!("Unable to read block-domains.txt as a bounded UTF-8 file"),
                }
            },
            Err(error) if error.kind() == io::ErrorKind::NotFound => (),
            Err(error) => log::warn!("Unable to open block-domains.txt: {error}"),
        }
        profile
    }

    pub(crate) fn save(&mut self) {
        if self.lock.is_none() {
            return;
        }
        if let Err(error) = self.write() {
            self.issue = Some(format!("Profile could not be saved. {error}"));
        } else {
            self.issue = None;
        }
    }

    fn write(&self) -> io::Result<()> {
        let data = json!({
            "version": 1,
            "search": self.search.label(),
            "mode": self.mode.label(),
            "blocking_disabled": !self.blocker.enabled(),
            "history": self.history,
            "bookmarks": self.bookmarks,
            "recent": self.recent,
            "session": self.session,
        });
        let temporary = self.path.with_extension("tmp");
        // A previous interrupted write is disposable while the profile lock is held.
        match fs::remove_file(&temporary) {
            Ok(()) => (),
            Err(error) if error.kind() == io::ErrorKind::NotFound => (),
            Err(error) => return Err(error),
        }
        let mut options = OpenOptions::new();
        options.create_new(true).write(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600);
        }
        let mut file = options.open(&temporary)?;
        serde_json::to_writer(&mut file, &data)?;
        file.flush()?;
        file.sync_all()?;
        drop(file);
        fs::rename(temporary, &self.path)
    }

    pub(crate) fn record_visit(&mut self, url: &Url) {
        if let Some(url) = persistable_url(url) {
            if self.history.first() == Some(&url) {
                return;
            }
            self.history.retain(|old| old != &url);
            self.history.insert(0, url);
            self.history.truncate(MAX_HISTORY);
        }
    }

    pub(crate) fn toggle_bookmark(&mut self, url: String) {
        if let Some(index) = self.bookmarks.iter().position(|item| *item == url) {
            self.bookmarks.remove(index);
        } else {
            self.bookmarks.insert(0, url);
            self.bookmarks.truncate(MAX_BOOKMARKS);
        }
        self.save();
    }

    pub(crate) fn record_closed_tab(&mut self, url: &Url) {
        if let Some(url) = persistable_url(url) {
            self.recent.insert(0, url);
            self.recent.truncate(MAX_RECENT);
            self.save();
        }
    }

    pub(crate) fn save_session(&mut self, urls: impl Iterator<Item = Url>) {
        let urls = urls
            .filter_map(|url| persistable_url(&url))
            .take(MAX_SESSION)
            .collect();
        self.session = urls;
        self.save();
    }
}

#[derive(Clone, Default)]
pub(crate) struct DomainBlocker {
    disabled: Arc<AtomicBool>,
    domains: Arc<[String]>,
}

impl DomainBlocker {
    pub(crate) fn enabled(&self) -> bool {
        !self.disabled.load(Ordering::Relaxed)
    }

    pub(crate) fn set_enabled(&self, enabled: bool) {
        self.disabled.store(!enabled, Ordering::Relaxed);
    }

    pub(crate) fn blocks_host(&self, host: &str) -> bool {
        const BUILTIN: &[&str] = &[
            "adservice.google.com",
            "doubleclick.net",
            "google-analytics.com",
            "googlesyndication.com",
            "scorecardresearch.com",
        ];
        if !self.enabled() {
            return false;
        }
        let mut domain = host.trim_end_matches('.');
        loop {
            if BUILTIN.binary_search(&domain).is_ok()
                || self
                    .domains
                    .binary_search_by(|entry| entry.as_str().cmp(domain))
                    .is_ok()
            {
                return true;
            }
            let Some((_, suffix)) = domain.split_once('.') else {
                return false;
            };
            domain = suffix;
        }
    }
}

fn read_urls(value: &Value, maximum: usize) -> Vec<String> {
    value
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(Value::as_str)
        .filter(|url| url.len() <= MAX_URL_BYTES)
        .filter_map(|url| persistable_url(&Url::parse(url).ok()?))
        .take(maximum)
        .collect()
}

pub(crate) fn persistable_url(url: &Url) -> Option<String> {
    if !matches!(url.scheme(), "http" | "https") || url.as_str().len() > MAX_URL_BYTES {
        return None;
    }
    let mut safe = url.clone();
    safe.set_password(None).ok()?;
    safe.set_username("").ok()?;
    safe.set_fragment(None);
    Some(safe.into())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn profile_round_trip_and_concurrent_writer() {
        let directory =
            std::env::temp_dir().join(format!("rust-browser-profile-{}", std::process::id()));
        fs::create_dir(&directory).unwrap();
        let url = Url::parse("https://user:secret@example.com/page#fragment").unwrap();
        let saved = "https://example.com/page";
        let mut profile = BrowserProfile::open(&directory);
        profile.search = SearchEngine::Bing;
        profile.mode = PerformanceMode::UltraLite;
        profile.record_visit(&url);
        profile.record_visit(&url);
        profile.toggle_bookmark(saved.into());
        profile.record_closed_tab(&url);
        profile.save_session(std::iter::once(url));

        let mut concurrent = BrowserProfile::open(&directory);
        assert!(concurrent.issue.is_some());
        concurrent.search = SearchEngine::Google;
        concurrent.save();
        drop(concurrent);
        drop(profile);

        let profile = BrowserProfile::open(&directory);
        assert_eq!(profile.search, SearchEngine::Bing);
        assert_eq!(profile.mode, PerformanceMode::UltraLite);
        assert_eq!(profile.history, [saved]);
        assert_eq!(profile.bookmarks, [saved]);
        assert_eq!(profile.recent, [saved]);
        assert_eq!(profile.session, [saved]);
        drop(profile);
        fs::remove_dir_all(directory).unwrap();
    }

    #[test]
    fn host_matching_respects_label_boundaries_and_custom_lists() {
        let blocker = DomainBlocker {
            domains: vec!["blocked.example.test".into()].into(),
            ..DomainBlocker::default()
        };
        let network = blocker.clone();
        assert!(network.blocks_host("stats.doubleclick.net."));
        assert!(!network.blocks_host("non-doubleclick.net"));
        assert!(!network.blocks_host("doubleclick.net.example.org"));
        assert!(network.blocks_host("a.blocked.example.test"));
        blocker.set_enabled(false);
        assert!(!network.blocks_host("doubleclick.net"));
    }

    #[test]
    fn internal_urls_are_never_persisted() {
        for url in [
            "file:///test",
            "data:text/html,hello",
            "servo:newtab",
            "about:blank",
        ] {
            assert!(persistable_url(&Url::parse(url).unwrap()).is_none());
        }
    }
}

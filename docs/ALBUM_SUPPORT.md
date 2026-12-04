# Album support: No Fixed Route

No Fixed Route is integrated as an upcoming debut album inside Releases, with independent English and Ukrainian pages:

- https://quietaccident.com/releases/no-fixed-route/
- https://quietaccident.com/ua/releases/no-fixed-route/

Release date: **December 11, 2026**. The official source confirms **15 tracks**. Their verified durations sum to **52:37**; this total is displayed in HTML. The official original 1254 × 1254 PNG cover is preserved, with 480px and 800px variants. The requested Spotify pre-save is the sole album button before release.

## Data and generation

`assets/js/albums.js` defines `window.QA_ALBUMS`, a separate JSON-compatible array. `published` controls public generation, `status` is explicitly `upcoming` or `released`, and one public album can have `featured: true`. `debut` controls debut-specific labels. Existing `QA_RELEASES` remains unchanged and independent.

Localized approved copy is stored in each album's `content.en` and `content.uk`. Tracks retain the official source order. The eleven titles/durations matching existing singles link to their pages and reference their existing recording IDs. Critical Status and the three instrumental versions are plain text with their verified durations; no single pages were created for them. If a future album includes alternate recordings, leave `releaseSlug` unset until recording identity is verified.

The tracked `scripts/album_support.py` renders both languages directly using the existing release page's navigation, footer, analytics and styling. It adds the featured block after the unchanged hero, an Albums section above Singles, and compact upcoming-album memberships below existing single content. It preserves all previous/next links and videos.

Run the standalone tracked builder:

```sh
python3 scripts/build_albums.py
python3 scripts/check_albums.py
python3 scripts/check_album_lifecycle.py
python3 scripts/check_seo.py --production
```

This works without the six scripts intentionally ignored by the user. No new runtime dependencies are introduced. The existing image tool uses the already-installed development dependency Pillow. The ignored local bilingual/AI builders are also adapted to call album rendering/index generation. Their usual full pipeline remains valid:

```sh
python3 scripts/build_uk.py
python3 scripts/configure_site.py https://quietaccident.com/
python3 scripts/build_ai_index.py
python3 scripts/check_ai_seo.py
python3 scripts/check_approved_content.py
node scripts/check-browser.cjs
```

On a fresh checkout the standalone builder seeds ignored content hashes from the committed sitemap before editing pages, retaining existing dates. Repeated builds leave HTML and content-based `lastmod` unchanged.

## Release day

After availability is confirmed, change the album entry's `status` to `released`. Add only verified album-specific URLs in `spotifyUrl`, `appleMusicUrl`, `youtubeMusicUrl`, `amazonMusicUrl`, `tidalUrl`, `audiomackUrl`, `itunesUrl`, or `deezerUrl`. Missing services produce no buttons. Run the builder/checks above. It switches the localized metadata, feature/card labels, membership wording and MusicAlbum status, replaces the pre-save with confirmed services, and updates sitemap dates where content changed. Merely reaching December 11 does not publish music automatically.

To add a future album, add another complete entry with a unique slug under the same Releases routes, its confirmed artwork/tracks, and both localized content objects. Set `debut: false` for subsequent albums and select only one `featured: true` entry. Cards sort by album release date; Latest Single and its three previous singles remain driven only by QA_RELEASES.

For an optional full album visualizer, provide a verified `videoUrl` and `videoMetadata` containing its actual `name`, `description`, `duration`, `uploadDate` and `thumbnailUrl`. No video section or VideoObject is emitted while the URL is empty. Generation rejects incomplete or malformed video metadata rather than guessing it.

## SEO and validation

- 30 indexable HTML pages, self-canonicals, reciprocal en/uk/x-default links, one H1, localized static copy and metadata.
- Stable MusicAlbum entity `https://quietaccident.com/releases/no-fixed-route/#album`, localized WebPage/BreadcrumbList entities and existing MusicGroup reused. Confirmed singles reference the album using `inAlbum`; the catalogue includes albums and singles.
- Track durations remain on MusicRecording entities. The album total remains visible in HTML; `duration` is omitted from MusicAlbum because Schema.org Validator does not support that property for this type.
- Official Schema.org Validator: both new album pages have zero errors and zero warnings.
- SEO, AI-search, approved-copy, crawl and browser smoke checks passed. All original artwork bytes, hero HTML, single metadata, release catalogue data, streaming URLs, artist profile links and video metadata were compared with the pre-change baseline and preserved. `robots.txt` is unchanged.
- Chrome: 150 checks covering all 30 pages at 375, 768, 1024, 1440 and 1920 pixels; no horizontal overflow, broken images, unexpected redirects or JavaScript exceptions. Representative album/home/catalogue screenshots inspected. EN/UA Share Album clipboard flow and singles with albums.js blocked passed.
- Isolated lifecycle tests passed for missing/empty album data, explicit release transition, partial services, multiple albums, optional tracks/artwork/video, and rejecting multiple featured selections.
- Standalone generation was tested after removing all six ignored scripts and local hash state; checks passed and committed sitemap dates remained unchanged.

## Missing or unverified information

No official artwork or tracklist is missing. Total runtime is the sum of the 15 official track durations. Public album listening URLs, ISRC/UPC and a full album visualizer have not been supplied; they are not guessed or displayed. The source matches the eleven known singles by title and duration; no independent ISRC comparison is available. If a different mastered recording is announced, its stable recording references must be revised.

Changes are prepared on `codex/album-support-no-fixed-route` for manual PR review. No merge or deployment is performed. Indexing and rich results are not guaranteed.

## Complete changed/created file list

- `AGENTS.md` (local, intentionally ignored)
- `about/index.html`
- `assets/css/style.css`
- `assets/i18n/uk.json`
- `assets/images/releases/No_Fixed_Route-480.png`
- `assets/images/releases/No_Fixed_Route-800.png`
- `assets/images/releases/No_Fixed_Route.png`
- `assets/js/albums.js`
- `assets/js/main.js`
- `assets/js/translations.js`
- `data/seo-content.json`
- `index.html`
- `llms.txt`
- `releases/black-ice/index.html`
- `releases/chervona-zona/index.html`
- `releases/dodai-vohniu/index.html`
- `releases/halia-drift/index.html`
- `releases/index.html`
- `releases/midnight-shchedryk/index.html`
- `releases/neon-between-us/index.html`
- `releases/night-pulse/index.html`
- `releases/night-vector/index.html`
- `releases/no-fixed-route/index.html`
- `releases/pid-shkiroiu/index.html`
- `releases/shibuya-night/index.html`
- `releases/street-mode/index.html`
- `scripts/.seo-state.json` (local, intentionally ignored)
- `scripts/album_support.py`
- `scripts/build_ai_index.py` (local, intentionally ignored)
- `scripts/build_albums.py`
- `scripts/build_uk.py` (local, intentionally ignored)
- `scripts/check_ai_seo.py` (local, intentionally ignored)
- `scripts/check_album_lifecycle.py`
- `scripts/check_albums.py`
- `scripts/check_approved_content.py` (local, intentionally ignored)
- `scripts/check_crawl.py`
- `scripts/check_seo.py`
- `scripts/optimize_images.py`
- `sitemap.xml`
- `ua/about/index.html`
- `ua/index.html`
- `ua/releases/black-ice/index.html`
- `ua/releases/chervona-zona/index.html`
- `ua/releases/dodai-vohniu/index.html`
- `ua/releases/halia-drift/index.html`
- `ua/releases/index.html`
- `ua/releases/midnight-shchedryk/index.html`
- `ua/releases/neon-between-us/index.html`
- `ua/releases/night-pulse/index.html`
- `ua/releases/night-vector/index.html`
- `ua/releases/no-fixed-route/index.html`
- `ua/releases/pid-shkiroiu/index.html`
- `ua/releases/shibuya-night/index.html`
- `ua/releases/street-mode/index.html`
- `docs/ALBUM_SUPPORT.md`

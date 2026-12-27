![Tidal-Media-Downloader](https://socialify.git.ci/Emrise-r/Tidal-Media-Downloader/image?description=1&font=Rokkitt&language=1&name=1&owner=1&pattern=Circuit%20Board&theme=Dark)

<div align="center">
  <h1>Tidal-Media-Downloader</h1>
  <a href="https://github.com/Emrise-r/Tidal-Media-Downloader/blob/master/LICENSE">
    <img src="https://img.shields.io/github/license/Emrise-r/Tidal-Media-Downloader.svg?style=flat-square" alt="License">
  </a>
  <a href="https://pypi.org/project/tidal-dl-max/">
    <img src="https://img.shields.io/pypi/v/tidal-dl-max.svg?style=flat-square" alt="PyPI version">
  </a>
  <a href="https://pypi.org/project/tidal-dl-max/">
    <img src="https://img.shields.io/pypi/pyversions/tidal-dl-max.svg?style=flat-square" alt="Python versions">
  </a>
</div>
<p align="center">
  A command-line tool that downloads tracks, albums, playlists and videos from TIDAL.
    <br>
        <a href="https://pypi.org/project/tidal-dl-max/">PyPI</a> |
        <a href="https://github.com/Emrise-r/Tidal-Media-Downloader#android-termux">Android (Termux)</a>
    <br>
</p>

> ## ⚠️ Fork notice
>
> This is a **fork** of [**yaronzz/Tidal-Media-Downloader**](https://github.com/yaronzz/Tidal-Media-Downloader)
> (Apache-2.0) — full credit to the original author for the project this builds on.
>
> What this fork adds:
> - **OAuth2 PKCE login** (API key index `5`), unlocking **HI_RES_LOSSLESS** (24-bit FLAC)
> - A per-OS `tidal://` callback handler so the browser login completes automatically
>   (Windows, Linux, macOS, and Android with the [login helper app](https://github.com/Emrise-r/Tidal-Media-Downloader#android-termux))
> - Verified support for **Python 3.10 – 3.14**
> - Corrected `Max-Q` reporting from `mediaMetadata` tags
>
> Published on PyPI as **[`tidal-dl-max`](https://pypi.org/project/tidal-dl-max/)** — the original
> `tidal-dl` name belongs to the upstream author. The installed **command is still `tidal-dl`**.
>
> ```bash
> pip install tidal-dl-max
> ```
>
> See the **Build from source** section below for the first-time PKCE login and per-OS notes.

## 📺 Installation 

```shell
pip install tidal-dl-max --upgrade
```

> The command is `tidal-dl`. (Upstream's original package is `pip3 install tidal-dl`, which is
> the device-flow build without PKCE / HI_RES_LOSSLESS.)

| USE                                                   | FUNCTION                   |
| ----------------------------------------------------- | -------------------------- |
| tidal-dl                                              | Show interactive interface |
| tidal-dl -h                                           | Show help-message          |
| tidal-dl -l "https://tidal.com/browse/track/70973230" | Download link              |
| tidal-dl -g                                           | Show the GUI (see below)   |

### GUI (Windows, Linux, macOS)

The GUI needs one extra package:

```shell
pip3 install PyQt5
```

Start it with `tidal-dl -g`. If you aren't logged in yet, click **Log in with TIDAL**.

## 🛠️ Build from source (PKCE / HI_RES_LOSSLESS fork)

> Most people should use `pip install tidal-dl-max` above. Build from source only to
> change the code or try something that isn't released yet.

**Prerequisites**

- Python **3.10 – 3.14** (verified on all five: install, import, and CLI run), `pip`, `git`
- Optional: **ffmpeg** on `PATH` (used by `pydub` for some audio conversions)

**Install (all platforms)**

```shell
git clone https://github.com/Emrise-r/Tidal-Media-Downloader.git
cd Tidal-Media-Downloader/TIDALDL-PY
git checkout feature/oauth2-pkce-flow
pip install .
tidal-dl
```

The console script installs to your user scripts dir (e.g. on Windows
`%APPDATA%\Python\Python3xx\Scripts`); make sure it's on `PATH`. If `pip` can't
overwrite `tidal-dl.exe`, close any running `tidal-dl` first (the exe is locked
while running).

**First-time login (PKCE)**

1. Run `tidal-dl`. The first time, it asks for an API key: enter `5` (_Tidal client (PKCE)_).
   If you already use another key, choose `7` → `5`. To log in again later, choose `2`.
2. A browser opens — sign in and authorize. The `tidal://` redirect is captured
   automatically: on first run the CLI registers a per-OS URL-scheme handler
   (`pkce_windows` / `pkce_linux` / `pkce_macos`) so the code is delivered back
   to the waiting session — no copy-paste needed.
3. Choose `5` (Settings-Quality) → `4` (Max = HI_RES_LOSSLESS).

If auto-capture ever fails, paste the `tidal://login/auth?code=…&state=…` URL
(visible in the browser's DevTools console / address bar) into the waiting
terminal — it's the built-in fallback.

### Per-OS notes

- **Windows — install the *classic* desktop TIDAL, not the Store app.** The
  Microsoft Store (MSIX) TIDAL — package `WiMPMusic` — claims the `tidal://`
  scheme at the app-manifest level, which **outranks this CLI's handler and
  steals the login redirect**. Use winget and verify the source is the plain
  `.exe` installer from `download.tidal.com`:

  ```powershell
  winget show TIDALMusicAS.TIDAL     # Installer Type: exe  (download.tidal.com)
  winget install --id TIDALMusicAS.TIDAL -e
  ```

  If you already have the Store version, remove it first so this CLI's handler
  wins, then install the classic one:

  ```powershell
  Get-AppxPackage WiMPMusic* | Remove-AppxPackage
  ```

- **Linux** - test with Ubuntu 22 LTS/Fedora 44, use with venv or pyenv to
  ignore os env impact

- **macOS** — no competing packaged app, so the handler registers and
  auto-capture works out of the box (manual paste remains the fallback).

### Android (Termux)

Termux can't receive the TIDAL login redirect itself, so a small companion app passes it on.

1. In Termux: `pkg install python`, then `pip install tidal-dl-max`.
2. Install the **[login helper app](https://github.com/Emrise-r/Tidal-Media-Downloader/releases/latest/download/tidal-dl-login-helper.apk)**
   (one time only). `tidal-dl` also offers this download at your first login.
3. Run `tidal-dl`, enter `5` when it asks for an API key, and sign in. (To log in again
   later, choose `2` in the menu.)
4. When Android asks which app to use, pick **tidal-dl login helper** → **Just once**.

The TIDAL app can stay installed. The helper only passes the login to `tidal-dl` on the same
phone and stores nothing; its source is in [`TIDALDL-ANDROID/`](https://github.com/Emrise-r/Tidal-Media-Downloader/tree/master/TIDALDL-ANDROID).

## 🤖 Features
- Download album \ track \ video \ playlist \ artist-albums

- Add metadata to songs

- Selectable video resolution and track quality

## 💽 User Interface

<img src="https://i.loli.net/2020/08/19/gqW6zHI1SrKlomC.png" alt="image" style="zoom: 50%;" />

![image-20220708105823257](https://s2.loli.net/2022/07/08/vV6HsxugwoDyGr8.png)

![image-20200806013705425](https://i.loli.net/2020/08/06/sPLowIlCGyOdpVN.png)

## Settings - Possible Tags

### Album

| Tag               | Example value                        |
| ----------------- | ------------------------------------ |
| {ArtistName}      | The Beatles                          |
| {AlbumArtistName} | The Beatles                          |
| {Flag}            | M/A/E  (Master/Dolby Atmos/Explicit) |
| {AlbumID}         | 55163243                             |
| {AlbumYear}       | 1963                                 |
| {AlbumTitle}      | Please Please Me (Remastered)        |
| {AudioQuality}    | LOSSLESS                             |
| {DurationSeconds} | 1919                                 |
| {Duration}        | 31:59                                |
| {NumberOfTracks}  | 14                                   |
| {NumberOfVideos}  | 0                                    |
| {NumberOfVolumes} | 1                                    |
| {ReleaseDate}     | 1963-03-22                           |
| {RecordType}      | ALBUM                                |
| {None}            |                                      |

### Track

| Tag               | Example Value                              |
| ----------------- | ------------------------------------------ |
| {TrackNumber}     | 01                                         |
| {ArtistName}      | The Beatles                                |
| {ArtistsName}     | The Beatles                                |
| {TrackTitle}      | I Saw Her Standing There (Remastered 2009) |
| {ExplicitFlag}    | (*Explicit*)                               |
| {AlbumYear}       | 1963                                       |
| {AlbumTitle}      | Please Please Me (Remastered)              |
| {AudioQuality}    | LOSSLESS                                   |
| {DurationSeconds} | 173                                        |
| {Duration}        | 02:53                                      |
| {TrackID}         | 55163244                                   |

### Video

| Tag               | Example Value                              |
| ----------------- | ------------------------------------------ |
| {VideoNumber}     | 00                                         |
| {ArtistName}      | DMX                                        |
| {ArtistsName}     | DMX, Westside Gunn                         |
| {VideoTitle}      | Hood Blues                                 |
| {ExplicitFlag}    | (*Explicit*)                               |
| {VideoYear}       | 2021                                       |
| {TrackID}         | 188932980                                  |

## ☕ Support

If you really like my projects and want to support me, you can buy me a coffee and star this project.

## 🎂 Contributors
This project exists thanks to all the people who contribute. 

<a href="https://github.com/Emrise-r/Tidal-Media-Downloader/graphs/contributors"><img src="https://contributors-img.web.app/image?repo=Emrise-r/Tidal-Media-Downloader" /></a>

## 🎨 Libraries and reference

- [aigpy](https://github.com/yaronzz/AIGPY)
- [python-tidal](https://github.com/tamland/python-tidal)
- [redsea](https://github.com/redsudo/RedSea)
- [tidal-wiki](https://github.com/Fokka-Engineering/TIDAL/wiki)

## 📜 Disclaimer
- Private use only.
- Need a Tidal-HIFI subscription. 
- You should not use this method to distribute or pirate music.
- It may be illegal to use this in your country, so be informed.

## Developing

Editable install so code changes are picked up without reinstalling:

```shell
cd TIDALDL-PY
pip uninstall -y tidal-dl tidal-dl-max
pip install -e .
```

For the GUI, also run `pip3 install PyQt5`.

Release steps for PyPI and the Android app are in
[AGENTS.md](https://github.com/Emrise-r/Tidal-Media-Downloader/blob/master/AGENTS.md#release).

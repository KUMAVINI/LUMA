# LUMA

[한국어](README.ko.md) · [License](LICENSE)

A Windows x64 music player for local collections. Browse albums, run a listening queue, and adjust a 32-band parametric EQ while music plays. You can also control it from a phone browser, or listen on the phone. A C++17 engine handles WASAPI playback and DSP. The desktop interface uses Python, Tk and Pillow. The desktop player and remote support English and Korean.

![Home screen with a sample library and customizable widgets](docs/home-en.png)

## Install

1. Download and run [LUMA-Setup.exe](https://github.com/KUMAVINI/LUMA/releases/latest/download/LUMA-Setup.exe). You need 64-bit Windows 10 or later.
2. Choose whether you want a desktop shortcut, then install. LUMA is always added to the Start menu. No administrator rights and no Python are needed.

LUMA has no code signature, so Windows may show "Windows protected your PC". If the file comes from this repository, select **More info → Run anyway**.

To update, close LUMA and run the new installer. To remove it, use **Windows Settings → Apps**. Your library, playlists and settings stay in both cases.

## First listen

1. Open LUMA from the Start menu or the desktop. It starts in Korean when Windows is displayed in Korean and in English otherwise. Change it in **Settings** or, on wider windows, in the top bar. LUMA saves your choice. The remote follows the desktop language until you choose a language on that device.
2. Select **Add music** to add files or a folder. Choose **Watch folder** to watch a folder for new tracks.
3. Open **Home → Edit widgets** to reorder or hide library counts, recent activity, shortcuts and most-played tracks.
4. Right-click a track or an album to play it next, or add it to the end of the queue or to a playlist. Drag tracks to reorder them in **Queue** and in playlists. **Play all** replaces the current queue, and **Manage → Bring back the last queue** undoes that. Use `•••` on a playlist to rename or delete it.
5. To use a phone, open **Sound → Remote**, select **Start remote** and scan the QR code.

LUMA opens where you left off, paused: volume, repeat, track, position and window size are kept. Media keys and headset buttons play, pause and change tracks, and the Windows media panel shows the track and its cover. Tracks that cannot be played are skipped with a notice.

Click **Signal path** beside the track title to inspect the source, processing, DSP, app volume, WASAPI stream and output without leaving your current view. In narrow windows the button becomes a colored dot. Green indicates DSP enabled, blue means DSP bypassed, purple means Direct and gray means idle or disconnected. These colors do not certify bit-perfect playback.

The bottom bar keeps transport controls on the left, track and progress information in the middle, and DSP, output and volume on the right. Click the output name in the footer or sidebar to switch devices without leaving the current screen. The picker marks the active device. Use the arrow keys and Enter, or choose **Output settings** for more options. Disable Direct before quick switching.

## Sound Studio

![Parametric EQ with an example response curve](docs/eq-en.png)

- **Sound → Parametric EQ** — Drag points for frequency and gain, scroll over the graph to adjust Q, or click the fields for precise values. The curve shows the selected channel's EQ and preamp response. It excludes convolution and room acoustics. A/B switches between two in-session EQ and preamp states.
- **Convolution** — Load a WAV impulse response or a supported CFG or ZIP package. The player matches channels and sample rate. Filters retain their original gain. Start with low volume.
- **Routing** — Set channel routing, gain, delay, polarity and stereo crossfeed. **Signal path** shows the source, processing and device formats.
- **Settings** — Select a WASAPI device, shared or exclusive mode, source-rate processing and up to eight channels. Shared output can be resampled by Windows. Gapless handoff requires compatible processing formats.

**Direct mode bypasses software volume and DSP. Turn down the amplifier first.** Direct PCM is limited to compatible 16/24-bit PCM WAV. Stereo DSF via DoP is experimental and requires a compatible DAC. The hardware output has not been independently verified. ASIO and native DSD are not implemented.

WAV, FLAC and MP3 are the primary formats. Other extensions depend on Windows Media Foundation codecs and a 384 MiB decoded PCM limit per fallback track. Windows N editions need Microsoft's Media Feature Pack for M4A, AAC and WMA.

## Phone remote

![Playing, queue and library screens on a phone](docs/phone-en.png)

Control the music on this PC from a phone browser. There is no LUMA app to install on the phone. The sound comes from the PC or the phone, as you choose.

- **Playing** — See the cover and change the position, volume, repeat and favorite.
- **Queue** — Pick a track, move it or remove it.
- **Library** — Search the albums and tracks on the PC, then play them or add them to the queue.
- **Signal path** — Follow the sound from source to output and switch DSP on or off.
- **Audio output** — Switch between **PC** and **This phone**. While music plays, the queue and the position move along.

On the phone you hear the original file from the PC, without conversion. The EQ and convolution of the PC are not applied, and formats the phone browser does not support, such as WMA, cannot be played. Away from home, FLAC and WAV use a lot of mobile data. LUMA must stay open on the PC while you listen.

### Connect

Open **Sound → Remote**, choose a connection, select **Start remote** and scan the QR code with the phone camera. You can also open the address and type the session code. Both connections can run at once.

| | Same Wi-Fi (default) | Tailscale |
|---|---|---|
| Install | Nothing | [Tailscale](https://tailscale.com/download) on the PC and phone |
| Works | On the same router as the PC | Away from home too |
| Encrypted | No | Yes |

- The remote stays off until you start it. Select **Turn off** or close the app to stop it.
- Use the Wi-Fi connection only on a network you trust. If Windows Firewall asks the first time, allow LUMA or the phone cannot open the page.
- If Tailscale is missing or signed out, the app shows the steps.
- The QR code contains the session code, so do not share it. The code changes each time LUMA starts.
- The remote uses port 8765 on the chosen network's address only and refuses connections from the internet.
- It lists up to 1,500 queue entries around the current track and the 20,000 most recently added tracks. While the PC is in Direct mode, its playback can only be paused.

## Build from source

Use Windows x64, Python 3.14 x64 with Tk, and Visual Studio 2022 Community with Desktop development with C++ and a Windows SDK. If Visual Studio is installed elsewhere, adjust the `vcvars64.bat` path in [build.cmd](Studio/build.cmd).

Run these PowerShell commands from the repository root.

```powershell
Set-Location Studio
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\build.cmd
.\.venv\Scripts\python.exe LumaApp.py
```

Close the player before packaging. The output is a single windowed executable at `Studio\dist\LUMA.exe`. The source repository excludes compiled binaries. With [Inno Setup 6](https://jrsoftware.org/isinfo.php) installed (`winget install JRSoftware.InnoSetup`), the installer `Studio\dist\LUMA-Setup.exe` is built as well. The version number is in [make.py](Studio/installer/make.py).

```powershell
.\.venv\Scripts\python.exe release.py
.\.venv\Scripts\python.exe validate.py
.\.venv\Scripts\python.exe verify_setup.py
```

## Verification

Run from `Studio` using the same environment. Some checks open the default Windows shared output with silence. The window test briefly opens a desktop window.

```powershell
foreach ($test in 'verify.py','verify_ux.py','verify_library.py','verify_views.py','verify_remote.py','verify_language.py','window_test.py') {
    .\.venv\Scripts\python.exe $test
    if ($LASTEXITCODE) { throw $test }
}
```

These tests cover synthetic PCM, DoP framing, FIR routing, EQ curves, widgets, queue and playlist editing, resuming a session, the phone remote server and its QR code, and window controls. They do not certify an external DAC.

## Shortcuts

| Action | Keys |
|---|---|
| Search / play first result | Ctrl+F / Enter |
| Add files / folder | Ctrl+O / Ctrl+Shift+O |
| Play or pause / mute | Space / Ctrl+M |
| Volume | Ctrl+Up, Ctrl+Down, or the wheel over the volume |
| Move 10 seconds | Left / Right |
| Previous / next | Ctrl+Left / Ctrl+Right |
| Queue / save playlist | Ctrl+Q / Ctrl+S |
| Move through a list | Up, Down, PageUp, PageDown, Home, End |
| Back / full screen | Alt+Left / F11 |

## Data

The local SQLite library and preferences live under `%LOCALAPPDATA%\LumaStudio`. Delete this folder after removing LUMA if you want them gone too. The folder watcher checks for additions every 45 seconds; stop it under **Add music → Watched folders**. Removed files are not automatically purged. **Settings → Clean up library** takes them out at once and keeps the music of drives that are not connected. Place UTF-8 `.lrc` lyrics beside the matching track.

## License

LUMA source is [MIT licensed](LICENSE). The bundled miniaudio header uses MIT-0. See [third-party notices](THIRD_PARTY_NOTICES.txt). The packaged app includes runtime notices accessible from the LUMA logo.

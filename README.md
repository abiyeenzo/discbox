# DiscBox

Open source Windows app that shows a disc in a box.

- Optical drive: lists the drives, shows the disc content in a tree, opens a file on double click, ejects the tray.
- HDMI capture: shows the picture and sound of a stand-alone disc player coming through a USB HDMI capture card, with fullscreen (F11) for projection.

- Diagnostic: checks the PC (optical drive, capture devices, cameras, display adapters, Thunderbolt/USB4) and says which way of reading a disc is available and what is missing.
- iPhone AirPlay: shows an iPhone or iPad screen and plays its sound on the PC. DiscBox starts and stops [UxPlay](https://github.com/FDH2/UxPlay) (GPL-3, separate program) which you put next to `DiscBox.exe` or install. On Windows it also needs Apple Bonjour and GStreamer.
- Wi-Fi hotspot: starts the Windows Mobile Hotspot so a phone can join the PC when there is no router. The PC must be online, Windows shares that connection.

Read [docs/THEORY.md](docs/THEORY.md) to see why a drive cannot be plugged straight into an HDMI port, and what the two supported setups are.

## Screenshots

![Disc content in a box](docs/img/disc.png)

![HDMI capture panel](docs/img/capture.png)

These images are rendered by `tools/screenshots.py` (the disc view shows a sample folder, the capture panel has no device plugged in). Run it to regenerate them.

## Download

Get `DiscBox.exe` from the latest [release](../../releases), or from the artifact of the latest build in the Actions tab. No install needed.

## Run from source

```
pip install -r requirements.txt
python run.py
```

Tests: `pip install -r requirements-dev.txt` then `QT_QPA_PLATFORM=offscreen pytest`.

## Build the exe

```
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name DiscBox run.py
```

The GitHub workflow does this on every push and attaches the exe to the release when you push a `v*` tag.

## Contributing

Issues and pull requests are welcome. Ideas: DVD-Video playback through VLC, audio CD track list, ISO mounting, capture resolution picker, Linux and macOS support for the drive view.

## License

MIT

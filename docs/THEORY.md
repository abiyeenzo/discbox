# Why a CD drive cannot be plugged into HDMI, and what works instead

## The idea

Plug a CD/DVD drive into the HDMI port of a PC and see its content in a window.

## Why it does not work as is

1. A CD drive speaks a storage protocol (SATA/ATAPI inside, USB-Mass-Storage outside).
   It moves blocks of data. It has no video encoder and no HDMI transmitter.
2. HDMI carries a pixel stream (TMDS or FRL) plus audio. It is one-way by design.
   The only return channels are DDC/EDID (screen description), CEC (remote control)
   and ARC/eARC (audio). None of them carries files.
3. The HDMI port of a PC is an output. It has no receiver chip, so nothing can be
   read from it. Laptops with an "HDMI IN" are extremely rare.

So "drive -> HDMI cable -> PC" has no electrical or logical meaning.

## What does work

| Case | Hardware | What DiscBox does |
|------|----------|-------------------|
| You have a drive | Internal SATA or external USB CD/DVD drive | Lists the drive, shows the disc content in a box, opens files, ejects. |
| You have a stand-alone player (DVD, Blu-ray, CD player with a screen output) | Player HDMI out -> USB HDMI capture card -> PC | Shows the player picture live in the window, with its sound, fullscreen for projection. |

A USB capture card (UVC class, 10 to 20 euros) is the missing receiver: it turns the
HDMI pixel stream back into a camera the OS understands. Windows lists it as a webcam,
and DiscBox reads it through Qt Multimedia.

## Limits

- Commercial discs with HDCP protection are blocked by the capture card, it shows black.
  Nothing in this project tries to bypass that.
- Latency of a capture card is around 50 to 150 ms, fine for movies, not for games.
- Audio CD tracks appear as .cda stubs on Windows, they are opened by the default player.

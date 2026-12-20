# Deeplo
Deeplo is a suite for photo conversion.

### Why i created it
---
You know those websites where you go to convert something, but you run into limits and other restrictions?

This was created for the purpose of easy and **simple** photo conversion; here are the supported formats: 

#### ✅ - SUPPORTED
#### ⚠️ - WORKS WITH COMPROMISES
#### ❌ - DONT WORK RIGHT NOW

| Format    | Support |
| -------- | ------- |
| PNG  |   ✅  |
| JPG, JPEG |  ✅    |
| BMP   | ✅   |
| WEBP | ✅ |
| ICO | ✅ |
| TIFF | ✅ |
| RAW | ⚠️ |
> The RAW format worked (even in Adobe software), but the issue is that the photo ends up becoming brighter—that’s why.
# Installation
### Binary 
1. Download binary from github
2. copy to /usr/bin or anywhere
3. use
### Source
1. Clone Repository using this command:
```sh
git clone https://github.com/thatpentagon/deeplo.git
```
2. make virtual env (especialy linux)
```sh
uv venv
```
3. Download Dependencies
```sh
uv pip install -r requirements.txt
```
4. Use it or build binary
```sh
chmod 755 bin_maker.sh
./bin_maker.sh
```
Usage is in docs/CHEATSHEET.md

## Short Notes
- Resizing sampler is **LANCZOS** (planned to support others)

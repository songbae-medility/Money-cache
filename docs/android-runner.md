# Android Runner

Money-cache v1 Android runner assumes:

- Android emulator or physical device reachable through `adb`
- Local PC installation of `scrcpy`
- `adb shell uiautomator dump` for UI structure inspection
- One dedicated operator-owned device profile per platform

Control model:

- `scrcpy` handles screen mirroring, input injection, and manual takeover
- `adb shell input` handles tap/swipe/keyevent/text commands
- `adb exec-out screencap -p` captures evidence screenshots
- `adb shell uiautomator dump` + XML parsing classifies gates and anchor drift

Approved app automation model:

- Official app opportunities stay non-runnable until an operator links an approved pattern
- Each approved pattern stores app package, activity hint, screen anchors, and deterministic action steps
- Unknown screens, biometric/OTP/CAPTCHA gates, location requirements, and pedometer flows immediately pause or fail-safe

Unsupported in v1:

- CAPTCHA bypass
- OTP automation
- biometric prompts
- location spoofing
- pedometer or sensor spoofing
- detection evasion

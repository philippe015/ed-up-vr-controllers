# Quest 3 → Xbox — Windows / Linux SteamVR experimental bridge

This is a separate, optional approach for players whose Xbox controller already
works in Elite Dangerous Odyssey. It uses SteamVR Input and either Windows XInput (optional vgamepad with existing ViGEmBus) or Linux uinput to
create a virtual Xbox 360-compatible device; no ED-UP DLL, game files, keyboard
bindings, Quest firmware or SteamVR settings are changed. This prototype is
not a native Quest firmware profile, a Meta-only runtime bridge or a WiVRn integration.

## Windows 11 — test Xbox detection first / Tester la détection

1. Close Elite and unplug the physical Xbox controller. Run the bridge as a normal user.
2. Install Python 3 (with py launcher and Tkinter), if not already present.
3. Double-click `quest-gamepad/prepare-windows.cmd` from the tools or source folder.
   It creates a private Python virtual environment with pinned libraries and sets
   `VGAMEPAD_SKIP_VIGEMBUS_INSTALL=true` before pip. It does not install a driver.
4. Windows output requires a working **existing** ViGEmBus kernel driver.
   Check in PowerShell:
   `Get-PnpDevice -PresentOnly | Where-Object FriendlyName -match 'ViGEm|Virtual Gamepad Emulation'`.
   ViGEmBus is retired and unsupported; no driver is included or installed by these tools.
   If absent, stop here; installing the archived driver is a separate, optional user
   decision. Official archived final release:
   https://github.com/nefarius/ViGEmBus/releases/tag/v1.22.0 .
   Do not bypass Windows driver signature or security checks.
5. Open Control Center → Quest 3 → Xbox → **Test detection**. Open `joy.cpl`
   with Win+R. The virtual Xbox device should appear while the helper runs.
   The probe is intentionally neutral and does not require the headset.
   Click Stop before proceeding. If it is absent, do not launch the game yet.
6. Connect the Quest via Quest Link and SteamVR; both controllers and the game
   must use the same SteamVR session. Native Meta-only OpenXR is not supported
   by this bridge. Enable SteamVR global overlay input manually if necessary.
   Click **Enable gamepad** before starting Elite in VR; leave the window running.
   In the game's on-foot control options, use the Xbox/gamepad preset or assign
   the virtual buttons. Do not expect a menu entry named Quest 3.
   Disable the experimental in-game keyboard/mouse controller bridge to avoid
   double inputs (including EDUP_VR_ONFOOT and F10 activation). No game files are modified.

Command-line equivalent from the folder containing quest_gamepad.py:

```powershell
.\.venv-quest\Scripts\python.exe .\quest_gamepad.py --probe
# Ctrl+C, then with SteamVR connected:
.\.venv-quest\Scripts\python.exe .\quest_gamepad.py --run
```

The Windows backend and detection flow are experimental. Fixture tests check
button mapping, XInput directions and the neutral probe; they do not prove
that the driver, hardware, VR runtime or Elite enumeration works on your PC.

## Manjaro — installation / first test

From the repository root, as the normal desktop user:

```bash
python3 -m venv .venv-quest
.venv-quest/bin/python -m pip install -r vr-controllers/quest-gamepad/requirements.txt
```

Connect both Quest 3 Touch controllers in SteamVR. The runtime must expose
Oculus Touch-compatible SteamVR inputs (binding controller type `oculus_touch`).
If ALVR exposes a different controller type, the current binding is not ready
for that device; the diagnostics report its type. In SteamVR developer settings,
manually enable the experimental global input from overlays / overlay input
overrides option, if available. It allows the bridge to receive bound inputs
while the game has focus and may suppress the corresponding native VR actions
while the bridge is active. The bridge never changes this setting itself.
Close SteamVR dashboard when playing.

Verify local-seat write access to `/dev/uinput` before using the bridge.
If the device is absent or access is denied, stop and diagnose the Linux
udev/logind configuration. Never run this bridge as root or make the device
world-writable.

Close the game and disconnect the physical Xbox gamepad for the first test.
Start the Control Center with `python3 vr-controllers/control_center.py` and
select **Quest 3 → Xbox (experimental)**, then **Enable gamepad**.
Or, from the repository root:

```bash
.venv-quest/bin/python vr-controllers/quest_gamepad.py --run
```

Keep it running, start Elite Dangerous normally in VR. The bridge creates the
virtual pad before the game starts but waits for an EliteDangerous64.exe SteamVR
scene PID, both controllers, valid active input actions, a closed dashboard
and neutral controls before emitting any gamepad input. If the scene PID cannot
be identified under Proton or global overlay input is not supported, it stays
neutral. Stop with Ctrl+C or the Control Center Stop button. Closing the bridge
releases all outputs and destroys the virtual device. Ensure the virtual pad
is recognized by Steam/Proton and choose the existing Xbox-style on-foot game
preset, or assign the virtual pad in the game's controller menu. Reusing the
exact old device-specific game bindings is not guaranteed. No automatic import
or modification of the game's .binds files.

Diagnostic without creating a gamepad:

```bash
.venv-quest/bin/python vr-controllers/quest_gamepad.py --diagnose
```

Test in Elite's VR scene (or with no active scene); close the SteamVR dashboard.
The diagnostic may temporarily capture the mapped VR actions via the overlay
priority but emits no virtual input device. If inactive, report the names and
controller type shown in the diagnostic.

## XRizer / WiVRn diagnostic

If the helper reports `Unsupported application type: Overlay`, it is using
XRizer rather than native SteamVR. XRizer v0.6 rejects overlay initialization.
The helper now checks the OpenVR registry and VR_OVERRIDE before loading VR;
it refuses known incompatible XRizer/OpenComposite runtimes. This is a safe
error message, not XRizer compatibility.

Read-only runtime and permission check (no SteamVR session initialized):

```bash
python3 vr-controllers/quest_gamepad.py --environment
```

If you **choose to use native SteamVR** and both the headset and Elite are
already connected to the same SteamVR session (not a separate WiVRn session),
the helper can use a process-local runtime override. Example for a Steam
library on an external disk (replace with your actual SteamVR directory):

```bash
.venv-quest/bin/python vr-controllers/quest_gamepad.py --diagnose --steamvr-path /path/to/SteamVR
```

The same `--steamvr-path` option can be supplied with `--run`. It validates
the native SteamVR client/server files and sets VR_OVERRIDE only in the helper
process. It does NOT modify the OpenVR registry, OpenXR manifest, WiVRn, Steam
launch options or the game's runtime. The game must separately be launched in
the same SteamVR session. Do not mix WiVRn/XRizer game and SteamVR bridge.

If WiVRn/XRizer is your working VR setup, keep it; a different integration
approach is required (for example, in-process OpenXR input). No native
WiVRn/XRizer bridge has been implemented or tested here.

## Proposed mapping / Correspondance

| Quest 3 | Virtual Xbox |
| --- | --- |
| Left and right sticks | Left and right sticks |
| Right A and B | A and B |
| Left X and Y | X and Y |
| Left and right index triggers | LT and RT (analog) |
| Left and right grips | LB and RB |
| Individual stick click | L3 and R3 |
| Both stick clicks + move left stick | D-pad |
| Both stick clicks + A or B | Start or Back |

Both stick clicks held together activate the D-pad/menu layer and suppress
the other gamepad outputs. Xbox Guide button and rumble are not implemented.
No aiming or automatic firing macro. The control directions, buttons and
trigger response are standard gamepad inputs only.

## Status

Pure Python fixture tests cover direction, axis ranges and conventions, button
mapping, neutral interlock, lost scene and invalid input, exact manifest action
coverage and mocked uinput cleanup. No SteamVR headset, real uinput device,
Proton enumeration, Quest hardware or game-side profile compatibility has been
validated in the build environment. This is a new experimental alternative,
not a replacement for the existing ED-UP on-foot patch. Do not run both input
paths simultaneously. Restore the original SteamVR setting after testing if
desired.

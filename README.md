# ED-UP VR Controllers — v0.9.20-preview

**By Philou Cyberpunk | Experimental community contribution | Windows x64 / OpenXR**

This development branch targets [official ED-UP v0.25.2](https://github.com/characterecho-sean/ed-unofficial-patch/releases/tag/v0.25.2), commit `40dd89d4fff007aeb9a28cf992b980acab7fe0a2`, Elite Dangerous build 337764. It is not the official ED-UP download or a stable VR release.

## Validation and downloads

- [Integrated Windows proof build](https://github.com/philippe015/ed-up-vr-controllers/actions/workflows/integrated-windows.yml?query=branch%3Afeature%2Fonfoot-vr-enhanced)
- [Diagnostic test-tools installer workflow](https://github.com/philippe015/ed-up-vr-controllers/actions/workflows/windows-test-installer.yml?query=branch%3Afeature%2Fonfoot-vr-enhanced)
- [Validation PR #1](https://github.com/philippe015/ed-up-vr-controllers/pull/1)
- [Website / French and English documentation](https://philippe015.github.io/ed-up-vr-controllers/)

Open the latest successful run for the intended version and inspect the artifacts. GitHub sign-in may be required; CI artifacts are temporary. No approved public v0.9.20 installer or physical headset test is claimed. Diagnostic tools do not alter game DLLs. Do not install raw build outputs or mix versions.

## Changes

- Updated pinned ED-UP source and synchronized preview package names.
- Corrected session attachment for OpenXR session recreation; added portable regression tests.
- Read-only game PE build preflight before installation, fail-closed on wrong build; recovery remains available after an update.
- Windows installation and recovery fixtures test these gates.
- The previous preview compiled on an older ED-UP revision. Physical Quest 3 and SteamVR testing, redistribution review, Linux/Proton/WiVRn and signing remain open.

[Technical documentation](vr-controllers/README.md) | [Windows validation plan](vr-controllers/VALIDATION-WINDOWS.md) | [Installer plan](vr-controllers/WINDOWS-RELEASE-PLAN.md) | [MIT license](LICENSE) | [Upstream proposal #272](https://github.com/characterecho-sean/ed-unofficial-patch/issues/272).

Independent 3D manipulation of native Odyssey objects is not implemented. The input bridge maps deliberate controller actions to keyboard/mouse input; experimental visualization is not native game interaction.

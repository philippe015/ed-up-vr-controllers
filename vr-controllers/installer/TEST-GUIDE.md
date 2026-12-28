# ED-UP VR Test Tools v0.9.21-preview / Outils de test

This diagnostic installer is independent of the full integrated game build. It installs only the viewer, French configuration utility, sample INI and read-only OpenXR diagnostic under the current user's LocalAppData. No administrator rights, game DLL installation, runtime changes or automatic game launch.

FR : installation automatique des outils uniquement. Aucun fichier du jeu n'est remplacé par Setup. Choisissez Français ou English et le clavier AZERTY ou QWERTY dans le panneau. Le panneau s’ouvre en mode simple et détecte les dossiers Steam et le runtime OpenXR. Après confirmation, Configuration automatique crée un nouveau fichier INI uniquement si aucun n'existe ; sinon il charge celui qui existe. Les touches sont des exemples AZERTY/QWERTY, pas les liaisons importées du jeu. Paramètres avancés permet l’enregistrement manuel avec sauvegarde .ini.bak. Ne pas configurer un jeu en cours d'exécution. Le visualiseur --demo utilise des poses simulées, sans casque. Le diagnostic OpenXR ne lance pas de session. Python 3.10+ avec Tkinter et le lanceur py sont nécessaires pour le panneau, pas pour le visualiseur. Si PowerShell bloque les scripts, respecter la politique locale ; ne pas la contourner.

EN: use the Start menu to launch the simulated viewer or the read-only OpenXR diagnostic. The bilingual Control Center requires Python 3.10+ with Tkinter and the py launcher. Choose English or Français and select QWERTY or AZERTY independently. Simple mode detects Steam folders and OpenXR, and creates a new QWERTY/AZERTY example profile only after confirmation; existing INIs are loaded, not overwritten. Game bindings are not imported. Advanced mode retains manual saving and one previous INI backup. Uninstall from Windows Settings; any game configuration saved manually by the Control Center is retained and must be restored separately if necessary. No game DLLs are installed, no physical VR gameplay test is enabled by this setup alone.

Full integrated build and package validation are still required before installing the actual game patch. Do not mix DLLs or install incomplete proof artifacts.

FR: https://github.com/philippe015/ed-up-vr-controllers/blob/main/README.md
EN: https://github.com/philippe015/ed-up-vr-controllers/blob/main/README.en.md

## Quest 3 → Xbox (Windows experiment)

FR : le bouton Quest 3 → Xbox propose **Tester la détection** (manette neutre, joy.cpl) et **Activer la manette** (SteamVR). Exécuter d’abord quest-gamepad/prepare-windows.cmd pour les bibliothèques Python optionnelles. Nécessite un pilote ViGEmBus déjà installé ; pilote archivé, non fourni et jamais installé automatiquement. Voir quest-gamepad/README.md. Le pont est indépendant du patch intégré ; aucune DLL du jeu n’est modifiée. Ne pas utiliser les deux ponts simultanément. Validation matérielle en attente.

EN: use the optional Quest 3 → Xbox dialog and Test detection before launching Elite. Prepare Python libraries with quest-gamepad/prepare-windows.cmd. Requires an existing ViGEmBus driver (retired, not bundled). See quest-gamepad/README.md. No driver or game DLL is installed. Real hardware/gameplay tests remain pending.

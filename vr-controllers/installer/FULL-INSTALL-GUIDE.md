# ED-UP VR — Installation complète expérimentale v0.9.20-preview (VR uniquement)

Base ciblée : ED-UP officiel v0.25.2, Elite Dangerous build 337764. Le contrôle avant copie lit uniquement les en-têtes PE x64 (stamp 0x6B2311B2, SizeOfImage 0x064DC000) et refuse les autres versions. Il ne valide ni l’authenticité du jeu ni le fonctionnement en VR. Une restauration reste possible après une mise à jour du jeu. Ne pas installer sur une version inconnue.

Windows x64, installation locale hors ligne, sans mise à jour automatique du projet d'origine. Fermer Elite Dangerous et son lanceur. Extraire tout le paquet, vérifier SHA256SUMS et exécuter Installer.cmd. Sélectionner le dossier contenant EliteDangerous64.exe (pas le dossier Steam racine). Le programme vérifie chaque fichier, refuse les mods et installations déjà présents et sauvegarde OpenVR dans .edup-vr-preview-backup et openvr_api_orig.dll. Ne pas lancer le jeu pendant l'opération. Droits d'écriture requis : aucun contournement des permissions. Le script utilise ExecutionPolicy Bypass uniquement pour son processus PowerShell, sans modifier la politique système.

Après installation, aucune variable d’environnement n’est requise. `edup-vr-tools.ini` est copié à côté du jeu avec le module activé. Lancer Elite en VR, cliquer dans la fenêtre, laisser les deux manettes au repos. Les commandes s’arment toutes seules en menu, vaisseau, SRV et à pied. F10 coupe ou réarme. `EDUP_VR_ONFOOT=0` désactive le module. Journal : `%LOCALAPPDATA%\EDUP-VR\edup-vr-controllers.log`. Le runtime OpenXR est celui configuré dans Windows.

## Installation guidée

1. Lancer le futur assistant Windows x64 et choisir la langue de Setup.
2. Le choix de lancer l'installation du patch est proposé en fin de Setup. Vous pouvez aussi utiliser Installer.cmd.
3. Sélectionner le dossier détecté (Steam ou Epic) ou utiliser Parcourir. La détection est indicative et en lecture seule, elle ne modifie aucun lanceur. Les installations Frontier ou personnalisées non détectées restent accessibles manuellement.
4. Confirmer le dossier et l'opération. Aucune copie si vous annulez. Suivre les trois étapes de vérification, sauvegarde et installation dans la console.
5. Utiliser Verifier.cmd (ou le raccourci de vérification du menu Démarrer) pour tester le dossier avant d'installer, sans modifier le jeu. Restaurer.cmd permet la récupération.

L'assistant et la console du module utilisent le français ; l'enveloppe Setup est bilingue. Les commandes de diagnostic en ligne de commande restent disponibles. La détection n'est pas un test de compatibilité : les vérifications de fichiers et de sauvegardes restent obligatoires.

## Restaurer ou réinstaller

Fermer le jeu puis exécuter Restaurer.cmd et choisir le même dossier. Les fichiers binaires et les notices modifiés par un autre programme bloquent la restauration afin d'éviter un écrasement. Les réglages modifiés (edup.ini, edup_profile.ini, edup-vr-tools.ini) sont copiés et vérifiés par SHA-256 dans .edup-vr-preview-backup/user-settings avant la restauration. Les fichiers de configuration sauvegardés portent leur empreinte et l'extension .bak ; ils ne sont pas réappliqués automatiquement.

Même après suppression de l'assistant Windows, une copie de Restaurer.cmd et du script de récupération reste dans .edup-vr-preview-backup. Ouvrir ce dossier dans le répertoire du jeu et sélectionner le même répertoire dans l'assistant. Ne jamais supprimer ces sauvegardes avant d'avoir vérifié le jeu. Une seconde restauration terminée ne modifie rien. Lors d'une nouvelle installation, l'ancienne sauvegarde restaurée est archivée automatiquement sous un nom unique ; aucun ancien réglage n'est écrasé.

Pour vérifier le dossier sans modifier les fichiers du jeu, lancer depuis PowerShell :
```powershell
.\install-patch.ps1 -Mode Check
```
Fermer le jeu, sélectionner le répertoire, puis lire le résultat. Retirer EDUP_VR_ONFOOT des variables utilisateur si inutile. Aucun jeu ni compte n'est inclus. Ne pas mélanger avec les DLL d'autres versions.

Build de preuve non signé. Tests sur dossier fictif uniquement ; Quest 3, SteamVR, permissions réelles et lancement d'Odyssey restent à valider. Distribution VR uniquement, EDHM et mode plat non inclus. Le package amont est vérifié avant assemblage ; aucun manifeste de mise à jour amont non signé ni lanceur auto-update n'est distribué.

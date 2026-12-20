# Diagnostics and usage statistics

[Français](#diagnostics-et-statistiques) · [Back to Dormer](../README.md) · [Privacy policy](https://dormernotch.com/privacy/)

This folder contains the parts of Dormer you can inspect to understand what happens when you send a report or allow anonymous statistics.

| File | What to look for |
| --- | --- |
| [Redact.swift](app/Redact.swift) | How the Mac removes details such as user names, file paths and email addresses from diagnostic text |
| [Tests](app/main.swift) | Examples of the original text and the expected result |
| [Stats.swift](app/Stats.swift) | Install, update and daily activity counts, plus the optional first-day feedback |
| [Diagnostic service](diag-worker/src/index.ts) | How the service processes reports and counts events |

Review any screenshots and personal details you attach yourself. To turn off anonymous statistics, go to **Settings › About › Help**.

## Run the redaction tests

From the repository root on a Mac with Swift installed, run the following in Terminal.

```sh
workdir=$(mktemp -d) &&
  swiftc source/app/Redact.swift source/app/main.swift -o "$workdir/redact-tests" &&
  "$workdir/redact-tests"
```

The code is available for review under the [Dormer license](LICENSE). All rights reserved.

---

# Diagnostics et statistiques

[Retour à Dormer](../README.fr.md) · [Confidentialité](https://dormernotch.com/fr/confidentialite/)

Tu peux consulter ici le code qui traite tes rapports et les statistiques anonymes.

| Fichier | Ce que tu peux vérifier |
| --- | --- |
| [Redact.swift](app/Redact.swift) | Comment ton Mac retire du texte du diagnostic les noms d’utilisateur, chemins de fichiers et adresses e-mail |
| [Tests](app/main.swift) | Des exemples de texte avant et après nettoyage |
| [Stats.swift](app/Stats.swift) | Les compteurs d’installation, de mise à jour et d’activité quotidienne, ainsi que l’avis facultatif après le premier jour |
| [Service de diagnostic](diag-worker/src/index.ts) | Comment le service traite les rapports et compte les événements |

Vérifie les captures et les informations que tu ajoutes toi-même au rapport. Pour couper les statistiques anonymes, va dans **Réglages › À propos › Aide**.

Pour tester le nettoyage, ouvre le Terminal à la racine du dépôt sur un Mac avec Swift et utilise la [commande ci-dessus](#run-the-redaction-tests).

Le code est consultable selon la [licence de Dormer](LICENSE). Tous droits réservés.

# Réponses aux rapports (maquette 76, Dormer 1.2)

Contrat entre l'app et le Worker `diag.dormernotch.com`. Toutes les routes gardent le contrôle du `User-Agent`
(commence par `Dormer`) et la limite par adresse. Rien n'est journalisé.

## 1. Envoyer un rapport : `POST /diagnostic` (route existante, élargie)

```json
{
  "title": "[D-2176-5495] Shayma — Les boutons… (Dormer 1.2)",
  "body": "## Diagnostic Dormer\n…",            // comme avant ; l'app y met déjà « **E-mail :** … »
  "images": [{ "type": "image/jpeg", "data": "<base64>" }],   // facultatif, 10 au plus, 1,5 Mo chacune (décodée)
  "replies": true                                // facultatif : la personne veut la réponse dans Dormer
}
```

- Images : le Worker les range dans le dépôt privé (`PUT /repos/{REPO}/contents/images/<uuid>/<n>.jpg|png`),
  puis ajoute au corps du ticket une section `### Captures` avec un lien `![capture n](…/blob/main/images/<uuid>/<n>.jpg?raw=true)`
  par image (visible seulement par les membres du dépôt privé). Type autre que jpeg/png, plus de 10, trop grosse : 413/400.
  Taille totale de la requête : 20 Mo au plus.
- `replies: true` : le Worker crée un code secret (32 octets aléatoires, hexadécimal), garde seulement son empreinte
  SHA-256 dans D1 (`threads(token_hash TEXT PRIMARY KEY, issue INTEGER NOT NULL, created TEXT NOT NULL)`) et le renvoie.
- Réponse : `201 {"number": 12, "token": "<64 hex>"}` (`token` seulement si `replies: true`). Si le code n'a pas pu être
  gardé, le ticket existe quand même : `201` sans `token`, et l'app annonce une réponse par e-mail.

## 2. Lire le fil : `GET /replies` avec `Authorization: Bearer <token>`

```json
{
  "number": 12,
  "messages": [
    { "id": 2123456789, "from": "dormer", "body": "Merci pour ton rapport !…", "created": "2026-12-17T14:10:00Z", "images": 1 },
    { "id": 2123459999, "from": "user",   "body": "Ça marche, merci !",          "created": "2026-12-17T15:02:00Z", "images": 0 }
  ]
}
```

- Seuls deux sortes de commentaires sortent : ceux du propriétaire du dépôt (`from: "dormer"`, auteur = propriétaire du
  dépôt, `author_association` = `OWNER`) et ceux que le Worker a écrits pour la personne (`from: "user"`, marqués par
  `<!-- dormer-user -->` au début). Rien d'autre (ni le corps du ticket, ni les commentaires de quelqu'un d'autre).
- `body` : le texte du commentaire sans le marqueur ni les lignes d'images (Markdown laissé tel quel).
- `images` : nombre d'images du commentaire, lisibles avec la route 3.
- Code inconnu : `401`. Ticket effacé : `410` (l'app arrête de vérifier). Un ticket fermé se lit encore, images comprises :
  la dernière réponse part souvent avec la fermeture. L'app s'arrête d'elle-même 14 jours après le dernier message.
  (Avant le 22/12/2026, un ticket fermé rendait aussi `410` ; l'app accepte les deux.)

## 3. Une image d'un message : `GET /replies/image?comment=<id>&n=<index>` avec `Authorization: Bearer <token>`

- Le commentaire doit appartenir au ticket du code et être de l'une des deux sortes ci-dessus, sinon `404`.
- Le Worker relit le commentaire avec `Accept: application/vnd.github.full+json` : son `body_html` contient les adresses
  signées et de courte durée des images jointes sur GitHub (privées). Il télécharge l'image `n` et la renvoie telle quelle
  (`Content-Type` d'origine, `Cache-Control: private, max-age=86400`).

## 4. Répondre : `POST /replies` avec `Authorization: Bearer <token>`

```json
{ "body": "Ça marche, merci !", "images": [{ "type": "image/png", "data": "<base64>" }] }
```

- Texte de 1 à 5 000 caractères, mêmes règles d'images que la route 1.
- Le Worker ajoute un commentaire au ticket : `<!-- dormer-user -->` + texte + section `### Captures`.
- Réponse : `201 {"id": 2123459999}`. Ticket fermé ou effacé : `410`.

## Purge (tâche quotidienne existante)

Les tickets de plus d'un an sont effacés comme avant ; en plus, leurs images (`images/<uuid>/`, retrouvées dans le corps
et les commentaires) sont supprimées du dépôt, et les lignes `threads` du ticket aussi.

## À faire par Yanis avant de déployer

- La clé `GITHUB_TOKEN` doit pouvoir écrire le **contenu** du dépôt `dormer-diagnostics` (images), en plus des tickets.
- Déploiement avec `cf deploy` dans `diag-worker/`, seulement sur son oui.

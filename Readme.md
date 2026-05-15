# parse_sms_backup

Pipeline Python pour traiter un export SMS/MMS Android (XML) :
découpe par semaine, extraction des pièces jointes, transcription audio (Whisper),
enrichissement XML, et génération d'un index HTML consultable.

> **Données personnelles** — aucun fichier XML, pièce jointe ni résultat généré
> ne sort du dépôt. Voir `.gitignore`.

---

## Prérequis

- Python 3.9+
- `make`
- GPU recommandé pour l'étape `transcribe` (Whisper large-v3)
- Votre fichier `sms_backup.xml` à la racine du projet (non versionné)

---

## Démarrage rapide

```bash
# 1. Créer le venv et installer les dépendances
make install

# 2. Lancer le pipeline complet (→ index.html)
make

# Ou étape par étape (voir ci-dessous)
```

Make est incrémental : si une étape est déjà faite, elle n'est pas relancée.

---

## Commandes disponibles

| Commande | Description |
|---|---|
| `make install` | Crée le venv et installe `requirements.txt` |
| `make` / `make all` | Pipeline complet → `index.html` |
| `make html` | Idem (alias explicite) |
| `make xml` | Export XML final → `conversations_final.xml` |
| `make clean` | Supprime tous les fichiers générés |

### Variables

```bash
make INPUT=mon_backup.xml TZ=America/Montreal
```

| Variable | Défaut | Description |
|---|---|---|
| `INPUT` | `sms_backup.xml` | Fichier source Android |
| `TZ` | `Europe/Paris` | Fuseau pour les semaines ISO |

---

## Pipeline — étapes

```
sms_backup.xml
      │
      ▼ step 1 — week_split.py
output_weeks/messages_YYYY_Www.xml
      │
      ▼ step 2 — extract_attachments.py
conversations/          (XML nettoyés, blobs base64 retirés)
attachments/            (images, audio, vidéos, PDFs)
      │
      ▼ step 3 — transcribe_audio.py  (GPU)
transcripts.xml
      │
      ▼ step 4 — augment_xml.py
conversations_augmented/  (XML + transcriptions injectées)
      │
      ├─▶ step 5 — generate_html.py  →  index.html
      └─▶ step 6 — export_final_xml.py  →  conversations_final.xml
```

### Détail des scripts

| Script | Entrée | Sortie |
|---|---|---|
| `src/week_split.py` | `sms_backup.xml` | `output_weeks/` |
| `src/extract_attachments.py` | `output_weeks/` | `conversations/` + `attachments/` |
| `src/transcribe_audio.py` | `attachments/` | `transcripts.xml` |
| `src/augment_xml.py` | `conversations/` + `transcripts.xml` | `conversations_augmented/` |
| `src/generate_html.py` | `conversations_augmented/` + `attachments/` | `index.html` |
| `src/export_final_xml.py` | `conversations_augmented/` | `conversations_final.xml` |

---

## Structure du dépôt

```
parse_sms_backup/
├── src/
│   ├── week_split.py
│   ├── extract_attachments.py
│   ├── transcribe_audio.py
│   ├── augment_xml.py
│   ├── generate_html.py
│   └── export_final_xml.py
├── static/
│   └── style.css
├── Makefile
├── requirements.txt
├── .gitignore
└── Readme.md

# Ignorés par git (données personnelles) :
# sms_backup.xml  ·  output_weeks/  ·  attachments/
# conversations/  ·  conversations_augmented/
# transcripts.xml  ·  conversations_final.xml  ·  index.html
```

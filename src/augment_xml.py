#!/usr/bin/env python3

import os
import xml.etree.ElementTree as ET

INPUT_DIR        = "conversations"
OUTPUT_DIR       = "conversations_augmented"
TRANSCRIPTS_FILE = "transcripts.xml"


def load_transcripts():
    transcripts = {}
    if not os.path.exists(TRANSCRIPTS_FILE):
        print(f"[ERROR] {TRANSCRIPTS_FILE} introuvable")
        return transcripts

    tree = ET.parse(TRANSCRIPTS_FILE)
    root = tree.getroot()

    for audio in root.findall("audio"):
        file    = audio.attrib.get("file")
        text_el = audio.find("text")
        if file and text_el is not None and text_el.text:
            transcripts[os.path.basename(file)] = text_el.text.strip()

    print(f"[INFO] {len(transcripts)} transcriptions chargées")
    return transcripts


def augment_conversation(file_path, transcripts):
    tree     = ET.parse(file_path)
    root     = tree.getroot()
    modified = False

    for part in root.findall(".//part"):
        ct = part.attrib.get("ct", "")
        cl = part.attrib.get("cl", "")
        if ct.startswith("audio/") and cl and cl.lower() != "null":
            basename = os.path.basename(cl)
            if basename in transcripts and part.find("transcription") is None:
                tr_el      = ET.Element("transcription")
                tr_el.text = transcripts[basename]
                part.append(tr_el)
                modified   = True

    return tree, modified


def main():
    transcripts = load_transcripts()
    if not transcripts:
        return

    if not os.path.isdir(INPUT_DIR):
        print(f"[ERROR] Dossier introuvable: {INPUT_DIR} — lancez d'abord l'étape extract_attachments")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    total   = 0
    changed = 0
    for file in sorted(os.listdir(INPUT_DIR)):
        if not file.endswith(".xml"):
            continue

        in_path        = os.path.join(INPUT_DIR,  file)
        tree, modified = augment_conversation(in_path, transcripts)

        out_path = os.path.join(OUTPUT_DIR, file)
        tree.write(out_path, encoding="utf-8", xml_declaration=True)

        total += 1
        if modified:
            changed += 1
            print(f"[OK]   {file}: enrichi")
        else:
            print(f"[SKIP] {file}: rien à ajouter")

    print(f"[DONE] {changed}/{total} fichiers enrichis -> {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

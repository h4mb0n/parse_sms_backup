#!/usr/bin/env python3

import os
import torch
import whisper
import xml.etree.ElementTree as ET

ATTACHMENTS_DIR = "attachments"
OUTPUT_XML      = "transcripts.xml"

AUDIO_EXTS = (".m4a", ".mp3", ".wav", ".ogg", ".flac", ".mp4")


def collect_audios():
    audio_files = []
    for root, _, files in os.walk(ATTACHMENTS_DIR):
        for file in files:
            if file.lower().endswith(AUDIO_EXTS):
                audio_files.append(os.path.join(root, file))
    return sorted(audio_files)


def main():
    print("[INFO] Chargement du modèle Whisper (large-v3, GPU si dispo)")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model  = whisper.load_model("large-v3").to(device)

    root_el     = ET.Element("transcripts")
    audio_files = collect_audios()

    for path in audio_files:
        rel_path = os.path.relpath(path, ATTACHMENTS_DIR)
        print(f"[INFO] Transcription: {rel_path}")
        try:
            result = model.transcribe(path, language="fr")
            text   = result["text"].strip()
        except Exception as e:
            print(f"[ERROR] {rel_path}: {e}")
            text = "[ERREUR transcription]"

        audio_el      = ET.SubElement(root_el, "audio", file=rel_path)
        text_el       = ET.SubElement(audio_el, "text")
        text_el.text  = text

    tree = ET.ElementTree(root_el)
    tree.write(OUTPUT_XML, encoding="utf-8", xml_declaration=True)
    print(f"[DONE] {len(audio_files)} fichiers transcrits -> {OUTPUT_XML}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import sys
import base64
import binascii
import xml.etree.ElementTree as ET

INPUT_DIR   = "output_weeks"
OUTPUT_DIR  = "conversations"
ATTACH_ROOT = "attachments"

EXT_MAP = {
    "image/jpeg": ".jpg", "image/jpg": ".jpg", "image/png": ".png",
    "image/gif": ".gif", "image/webp": ".webp", "image/heic": ".heic",
    "video/mp4": ".mp4", "video/3gpp": ".3gp", "video/webm": ".webm",
    "audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/ogg": ".ogg",
    "audio/wav": ".wav", "audio/aac": ".aac", "audio/mp4": ".m4a",
    "application/pdf": ".pdf", "application/ogg": ".ogg",
}

SMIL_NAMES = {"smil.xml", "smil.smil"}
SMIL_CT    = {"application/smil"}

BASE64_RE = re.compile(r'^[A-Za-z0-9+/=\s]+$')


def is_probable_base64(s: str) -> bool:
    if not s:
        return False
    if len(s) < 16:
        return False
    if not BASE64_RE.match(s):
        return False
    l = len(s.strip())
    if l % 4 not in (0, 2, 3):
        return False
    try:
        base64.b64decode(s, validate=True)
        return True
    except Exception:
        try:
            base64.b64decode(s)
            return True
        except Exception:
            return False


def sanitize_filename(name: str) -> str:
    name = name.replace("\\", "_").replace("/", "_").strip()
    name = re.sub(r"\s+", "_", name)
    name = re.sub(r"[^\w\.\-\+_]", "_", name)
    return name or "file"


def pick_extension(ct: str, fallback_from_name: str = "") -> str:
    if ct in EXT_MAP:
        return EXT_MAP[ct]
    _, ext = os.path.splitext(fallback_from_name)
    return ext.lower()


def build_filename(prefix: str, mms_id: str, seq: str, ct: str, cl: str) -> str:
    base = f"{prefix}_{mms_id or 'msg'}_{seq or '0'}"
    ext = pick_extension(ct, cl)
    if not ext:
        major = (ct or "").split("/", 1)[0]
        ext = {
            "image": ".bin", "video": ".bin", "audio": ".bin",
            "application": ".bin", "text": ".txt"
        }.get(major, ".bin")
    return sanitize_filename(base + ext)


def should_skip_smil(ct: str, cl: str) -> bool:
    if (ct or "").lower() in SMIL_CT:
        return True
    if not cl:
        return False
    cl_low = cl.lower()
    return cl_low in SMIL_NAMES or cl_low.endswith(".smil") or "smil" in cl_low


def extract_parts_to_files(week_id: str, mms_el: ET.Element) -> int:
    saved_count = 0
    attach_dir = os.path.join(ATTACH_ROOT, week_id)
    os.makedirs(attach_dir, exist_ok=True)

    mms_id = (mms_el.attrib.get("_id") or "").strip()

    for part in mms_el.findall("./parts/part"):
        ct       = (part.attrib.get("ct") or "").strip().lower()
        cl       = part.attrib.get("cl") or ""
        seq      = part.attrib.get("seq") or ""
        text_attr = part.attrib.get("text") or ""
        data_attr = part.attrib.get("data") or ""

        if ct == "text/plain":
            part.set("saved", "0")
            continue

        if should_skip_smil(ct, cl):
            part.set("skipped", "smil")
            for k in ("path", "saved"):
                if k in part.attrib:
                    del part.attrib[k]
            continue

        major  = (ct or "").split("/", 1)[0]
        prefix = {"image": "image", "video": "video", "audio": "audio"}.get(major, "file")

        cl_sane = sanitize_filename(cl) if cl and cl.lower() != "null" else ""
        if not cl_sane or os.path.splitext(cl_sane)[1] == "":
            cl_sane = build_filename(prefix, mms_id, seq, ct, cl_sane)

        out_path = os.path.join(attach_dir, cl_sane)

        if os.path.exists(out_path):
            stem, ext = os.path.splitext(cl_sane)
            idx = 1
            while os.path.exists(os.path.join(attach_dir, f"{stem}_{idx}{ext}")):
                idx += 1
            cl_sane  = f"{stem}_{idx}{ext}"
            out_path = os.path.join(attach_dir, cl_sane)

        payload_b64 = data_attr or (text_attr if is_probable_base64(text_attr) else "")

        if payload_b64:
            try:
                raw = base64.b64decode(payload_b64.encode("utf-8"), validate=False)
                with open(out_path, "wb") as f:
                    f.write(raw)
                saved_count += 1
            except (binascii.Error, ValueError):
                pass

        rel_path = os.path.join(ATTACH_ROOT, week_id, cl_sane).replace("\\", "/")
        part.set("cl",    cl_sane)
        part.set("path",  rel_path)
        part.set("saved", "1" if os.path.exists(out_path) else "0")

        if "data" in part.attrib:
            del part.attrib["data"]
        if part.attrib.get("text") and is_probable_base64(part.attrib.get("text")):
            part.set("text", "")

    return saved_count


def process_file(src_xml_path: str, dst_xml_path: str) -> tuple[int, int]:
    tree = ET.parse(src_xml_path)
    root = tree.getroot()

    count_msgs  = 0
    count_saved = 0

    for mms in root.findall("mms"):
        count_msgs += 1
        week_id     = os.path.splitext(os.path.basename(src_xml_path))[0]
        count_saved += extract_parts_to_files(week_id, mms)

    os.makedirs(os.path.dirname(dst_xml_path), exist_ok=True)
    tree.write(dst_xml_path, encoding="utf-8", xml_declaration=True)
    return count_msgs, count_saved


def main():
    if not os.path.isdir(INPUT_DIR):
        print(f"[ERROR] Dossier introuvable: {INPUT_DIR}")
        sys.exit(1)

    os.makedirs(OUTPUT_DIR,  exist_ok=True)
    os.makedirs(ATTACH_ROOT, exist_ok=True)

    files = sorted(f for f in os.listdir(INPUT_DIR)
                   if f.startswith("messages_") and f.endswith(".xml"))

    if not files:
        print(f"[WARN] Aucun fichier messages_*.xml dans {INPUT_DIR}")
        return

    for fname in files:
        src = os.path.join(INPUT_DIR,  fname)
        dst = os.path.join(OUTPUT_DIR, fname)
        try:
            msgs, saved = process_file(src, dst)
            print(f"[OK] {fname}: {msgs} msgs, {saved} PJ -> {dst}")
        except Exception as e:
            print(f"[ERROR] {fname}: {e}")

    print("[DONE] Extraction terminée.")


if __name__ == "__main__":
    main()

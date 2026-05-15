#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import xml.etree.ElementTree as ET

SOURCE_DIR  = "conversations_augmented"
OUTPUT_XML  = "conversations_final.xml"


def parse_sms(sms_el):
    who  = "sent" if sms_el.attrib.get("type") == "2" else "received"
    date = sms_el.attrib.get("readable_date", "") or sms_el.attrib.get("date", "")
    body = sms_el.attrib.get("body", "").strip()
    return {"who": who, "date": date, "body": body, "attachments": []}


def parse_mms(mms_el):
    who  = "sent" if mms_el.attrib.get("msg_box") == "2" else "received"
    date = mms_el.attrib.get("readable_date", "") or mms_el.attrib.get("date", "")

    body_texts  = []
    attachments = []

    for part in mms_el.findall("./parts/part"):
        ct   = (part.attrib.get("ct") or "").lower()
        cl   = (part.attrib.get("cl") or "").strip()
        path = part.attrib.get("path") or ""

        if ct == "text/plain":
            t = part.attrib.get("text") or ""
            if t and t.lower() != "null":
                body_texts.append(t)
        elif cl and cl.lower() != "null" and path:
            att = {"type": ct or "unknown", "path": path}
            trans_el = part.find("transcription")
            if trans_el is not None and trans_el.text:
                att["transcription"] = trans_el.text.strip()
            attachments.append(att)

    return {
        "who":         who,
        "date":        date,
        "body":        "\n".join(body_texts).strip(),
        "attachments": attachments,
    }


def indent(elem, level=0):
    i = "\n" + level * "  "
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = i + "  "
        for e in elem:
            indent(e, level + 1)
        if not elem.tail or not elem.tail.strip():
            elem.tail = i
    elif level and (not elem.tail or not elem.tail.strip()):
        elem.tail = i


def main():
    if not os.path.isdir(SOURCE_DIR):
        print(f"[ERROR] Dossier introuvable: {SOURCE_DIR} — lancez d'abord le pipeline complet")
        return

    root_out = ET.Element("conversations")

    files = sorted(f for f in os.listdir(SOURCE_DIR) if f.endswith(".xml"))
    for fname in files:
        week_id = os.path.splitext(fname)[0]
        tree    = ET.parse(os.path.join(SOURCE_DIR, fname))
        root    = tree.getroot()

        conv_el = ET.SubElement(root_out, "conversation", week=week_id)

        for sms in root.findall("sms"):
            msg    = parse_sms(sms)
            sms_el = ET.SubElement(conv_el, "sms", who=msg["who"], date=msg["date"])
            if msg["body"]:
                ET.SubElement(sms_el, "body").text = msg["body"]

        for mms in root.findall("mms"):
            msg    = parse_mms(mms)
            mms_el = ET.SubElement(conv_el, "mms", who=msg["who"], date=msg["date"])
            if msg["body"]:
                ET.SubElement(mms_el, "body").text = msg["body"]
            if msg["attachments"]:
                atts_el = ET.SubElement(mms_el, "attachments")
                for att in msg["attachments"]:
                    file_el = ET.SubElement(atts_el, "file",
                                            type=att["type"], path=att["path"])
                    if "transcription" in att:
                        ET.SubElement(file_el, "transcription").text = att["transcription"]

    indent(root_out)
    ET.ElementTree(root_out).write(OUTPUT_XML, encoding="utf-8", xml_declaration=True)
    print(f"[DONE] Export XML -> {OUTPUT_XML}")


if __name__ == "__main__":
    main()

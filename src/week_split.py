#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
import os
import sys

try:
    from zoneinfo import ZoneInfo
except Exception:
    ZoneInfo = None


def parse_args():
    p = argparse.ArgumentParser(
        description="Découpe un XML SMS/MMS en fichiers hebdomadaires (ISO)."
    )
    p.add_argument("-i", "--input", default="sms_backup.xml", help="Fichier XML source (export Android)")
    p.add_argument("-o", "--output", default="output_weeks", help="Dossier de sortie")
    p.add_argument("--log-every", type=int, default=5000, help="Afficher un log tous les N messages lus")
    p.add_argument("--tz", default="Europe/Paris", help="Fuseau horaire pour le calcul des semaines ISO")
    return p.parse_args()


def to_datetime(ms_str: str, tzname: str):
    if not ms_str:
        return None
    try:
        ts = int(ms_str) / 1000.0
        if ZoneInfo is not None:
            tz = ZoneInfo(tzname)
            return datetime.fromtimestamp(ts, tz=tz)
        else:
            return datetime.fromtimestamp(ts)
    except Exception as e:
        print(f"[WARN] Impossible de parser la date '{ms_str}': {e}")
        return None


def main():
    args = parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output)

    if not input_path.exists():
        print(f"[ERROR] Fichier introuvable: {input_path}")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Ouverture: {input_path}")
    print(f"[INFO] Sortie:    {output_dir}")
    if ZoneInfo is None:
        print("[WARN] 'zoneinfo' indisponible → utilisation du fuseau local.")
    else:
        print(f"[INFO] Fuseau:   {args.tz}")

    all_messages = []
    count = 0

    for event, elem in ET.iterparse(str(input_path), events=("end",)):
        if elem.tag in ("sms", "mms"):
            date_ms = elem.attrib.get("date")
            dt = to_datetime(date_ms, args.tz)
            if dt is not None:
                all_messages.append((dt, elem))
            count += 1
            if args.log_every and count % args.log_every == 0:
                print(f"[INFO] {count} messages chargés...")

    print(f"[INFO] Fin du chargement: {count} messages collectés")

    all_messages.sort(key=lambda x: x[0])
    print("[INFO] Tri chronologique terminé")

    weeks = {}
    for dt, elem in all_messages:
        iso = dt.isocalendar()
        key = (iso[0], iso[1])
        if key not in weeks:
            weeks[key] = []
        weeks[key].append(elem)

    print(f"[INFO] Semaines détectées: {len(weeks)}")

    for (year, week), elems in sorted(weeks.items()):
        print(f"[INFO] Semaine {week:02d} - {year} : {len(elems)} messages")
        new_root = ET.Element("smses")
        for e in elems:
            new_root.append(e)

        out_file = output_dir / f"messages_{year}_W{week:02d}.xml"
        tree_out = ET.ElementTree(new_root)
        tree_out.write(out_file, encoding="utf-8", xml_declaration=True)
        print(f"[OK]  --> {out_file}")

    print("[DONE] Découpage terminé !")


if __name__ == "__main__":
    main()

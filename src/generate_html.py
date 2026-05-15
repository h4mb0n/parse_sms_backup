#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import html
import xml.etree.ElementTree as ET

SOURCE_DIR  = "conversations_augmented"
ATTACH_BASE = "attachments"
STATIC_DIR  = "static"
OUTPUT_HTML = "index.html"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".heic"}
VIDEO_EXTS = {".mp4", ".webm", ".mov", ".m4v", ".avi", ".mkv"}
AUDIO_EXTS = {".mp3", ".ogg", ".wav", ".m4a", ".aac", ".flac", ".opus"}
PDF_EXTS   = {".pdf"}

URL_RE = re.compile(r'(?P<url>(?:https?://|www\.)[^\s<>"\]\)]+)', re.IGNORECASE)

EMOJI_MAP = {
    ":-)": "🙂", ":)": "🙂", "(:": "🙂",
    ":-D": "😄", ":D": "😄",
    ":-(": "☹️", ":(": "☹️",
    ";-)": "😉", ";)": "😉",
    ":-P": "😛", ":P": "😛",
}


def parse_ts(val: str) -> int:
    if not val:
        return -1
    try:
        t = int(val)
        if t < 10**12:
            t *= 1000
        return t
    except Exception:
        return -1


def linkify_text(txt: str) -> str:
    if not txt:
        return ""
    safe = html.escape(txt)
    for k, v in EMOJI_MAP.items():
        safe = safe.replace(html.escape(k), v)

    def _repl(m):
        raw  = m.group("url")
        href = raw if not raw.startswith("www.") else "http://" + raw
        return f'<a href="{href}" target="_blank" rel="noopener noreferrer">{raw}</a>'

    safe = URL_RE.sub(_repl, safe)
    return safe.replace("\n", "<br>")


def parse_week_xml(path_xml: str):
    week_base    = os.path.splitext(os.path.basename(path_xml))[0]
    att_week_dir = os.path.join(ATTACH_BASE, week_base)

    tree = ET.parse(path_xml)
    root = tree.getroot()
    out  = []

    for sms in root.findall("sms"):
        who       = "sent" if (sms.attrib.get("type") == "2") else "received"
        date_disp = sms.attrib.get("readable_date", "") or sms.attrib.get("date", "")
        ts        = parse_ts(sms.attrib.get("date", ""))
        body      = (sms.attrib.get("body") or "").strip()
        out.append({"who": who, "date": date_disp, "body": body,
                    "attachments": [], "transcript": None, "ts": ts})

    for mms in root.findall("mms"):
        who       = "sent" if (mms.attrib.get("msg_box") == "2") else "received"
        date_disp = (mms.attrib.get("readable_date", "")
                     or mms.attrib.get("date", "")
                     or mms.attrib.get("date_sent", ""))
        ts        = parse_ts(mms.attrib.get("date") or mms.attrib.get("date_sent") or "")

        texts = [
            t for part in mms.findall("./parts/part")
            if (part.attrib.get("ct") or "").lower() == "text/plain"
            for t in [part.attrib.get("text") or ""]
            if t and t.lower() != "null"
        ]
        body = "\n".join(texts).strip()

        att_links = []
        for part in mms.findall("./parts/part"):
            ct = (part.attrib.get("ct") or "").lower()
            if ct == "text/plain":
                continue
            cl = (part.attrib.get("cl") or "").strip()
            if cl and cl.lower() not in {"null", "smil.xml"}:
                att_links.append(os.path.join(att_week_dir, cl))

        transcripts = [
            tr_el.text.strip()
            for part in mms.findall("./parts/part")
            for tr_el in [part.find("transcription")]
            if tr_el is not None and tr_el.text
        ]
        transcript = "\n".join(transcripts) if transcripts else None

        out.append({"who": who, "date": date_disp, "body": body,
                    "attachments": att_links, "transcript": transcript, "ts": ts})

    out.sort(key=lambda m: (m["ts"], m["who"] == "sent"))
    return out


def human_week_title(week_file: str) -> str:
    base = os.path.splitext(week_file)[0]
    try:
        parts = base.split("_")
        return f"{parts[1]} — Semaine {parts[2].replace('W', '')}"
    except Exception:
        return base


def ext_of(path: str) -> str:
    return os.path.splitext(path)[1].lower()


def render_attachment(att_rel: str) -> str:
    e     = ext_of(att_rel)
    fname = html.escape(os.path.basename(att_rel))
    if e in IMAGE_EXTS:
        return (f'<a href="{att_rel}" class="thumb" data-viewer="img">'
                f'<img src="{att_rel}" alt="{fname}"></a>')
    if e in VIDEO_EXTS:
        return f'<a class="file video" href="{att_rel}" target="_blank" rel="noopener">▶️ Vidéo — {fname}</a>'
    if e in AUDIO_EXTS:
        return f'<a class="file audio" href="{att_rel}" target="_blank" rel="noopener">🎧 Audio — {fname}</a>'
    if e in PDF_EXTS:
        return f'<a class="file pdf" href="{att_rel}" target="_blank" rel="noopener">📄 PDF — {fname}</a>'
    return f'<a class="file other" href="{att_rel}" target="_blank" rel="noopener">📎 {fname}</a>'


def gather_all():
    if not os.path.isdir(SOURCE_DIR):
        print(f"[ERROR] Dossier {SOURCE_DIR} introuvable")
        return []

    weeks      = []
    total_msgs = 0
    total_atts = 0

    for fname in sorted(os.listdir(SOURCE_DIR)):
        if not fname.endswith(".xml"):
            continue
        msgs        = parse_week_xml(os.path.join(SOURCE_DIR, fname))
        total_msgs += len(msgs)
        total_atts += sum(len(m["attachments"]) for m in msgs)
        weeks.append({"file": fname, "title": human_week_title(fname), "messages": msgs})
        print(f"[OK] {fname}: {len(msgs)} msgs, {sum(len(m['attachments']) for m in msgs)} PJ")

    print(f"[DONE] {len(weeks)} semaines, {total_msgs} messages, {total_atts} PJ")
    return weeks


def build_html(weeks) -> str:
    lines = []
    lines.append(f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <title>Conversations</title>
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="stylesheet" href="{STATIC_DIR}/style.css">
</head>
<body class="dark">

<header class="site-header">
  <h1>Conversations</h1>
  <p class="muted">Tout-en-un • {len(weeks)} semaines</p>
  <button id="darkmode-toggle">🌙 Jour/Nuit</button>
</header>

<main class="container">
  <nav class="weeks-nav">""")

    for w in weeks:
        anchor = html.escape(os.path.splitext(w["file"])[0])
        lines.append(f'    <a href="#{anchor}" class="week-chip">{html.escape(w["title"])}</a>')
    lines.append("  </nav>")

    for w in weeks:
        anchor = html.escape(os.path.splitext(w["file"])[0])
        lines.append(f'\n  <section id="{anchor}" class="week-section">')
        lines.append(f'    <h2>{html.escape(w["title"])}</h2>')
        lines.append('    <div class="thread">')

        for msg in w["messages"]:
            cls = "sent" if msg["who"] == "sent" else "received"
            lines.append(f'      <div class="msg {cls}">')
            if msg["date"]:
                lines.append(f'        <div class="meta">{html.escape(msg["date"])}</div>')
            if msg["body"]:
                lines.append(f'        <div class="text">{linkify_text(msg["body"])}</div>')
            if msg["attachments"]:
                lines.append('        <div class="attachments">')
                for att in msg["attachments"]:
                    lines.append(f'          {render_attachment(att)}')
                lines.append('        </div>')
            if msg.get("transcript"):
                lines.append(f'        <div class="transcript">{linkify_text(msg["transcript"])}</div>')
            lines.append('      </div>')

        lines.append('    </div>')
        lines.append('  </section>')

    lines.append("""
</main>

<div id="viewer" class="viewer hidden">
  <button class="viewer-close" aria-label="Fermer">×</button>
  <img id="viewer-img" alt="">
</div>

<footer class="site-footer">
  <p class="muted">Généré automatiquement</p>
</footer>

<script>
document.addEventListener("click", function(e){
  const a = e.target.closest('a[data-viewer="img"]');
  if (!a) return;
  e.preventDefault();
  document.getElementById("viewer-img").src = a.getAttribute("href");
  document.getElementById("viewer").classList.remove("hidden");
  document.body.classList.add("noscroll");
});
document.querySelector(".viewer-close").addEventListener("click", function(){
  document.getElementById("viewer").classList.add("hidden");
  document.getElementById("viewer-img").src = "";
  document.body.classList.remove("noscroll");
});
document.getElementById("viewer").addEventListener("click", function(e){
  if (e.target.id === "viewer") document.querySelector(".viewer-close").click();
});
document.getElementById("darkmode-toggle").addEventListener("click", () => {
  document.body.classList.toggle("dark");
});
</script>

</body>
</html>""")
    return "\n".join(lines)


def main():
    weeks = gather_all()
    if not weeks:
        return
    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(build_html(weeks))
    print(f"[DONE] {OUTPUT_HTML}")


if __name__ == "__main__":
    main()

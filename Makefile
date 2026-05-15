PYTHON  := venv/bin/python
INPUT   ?= sms_backup.xml
TZ      ?= Europe/Paris

.PHONY: all html xml install clean

# ── Default: full pipeline → HTML viewer ──────────────────
all: html

# ── venv + deps ───────────────────────────────────────────
venv/bin/activate: requirements.txt
	python3 -m venv venv
	venv/bin/pip install --upgrade pip --quiet
	venv/bin/pip install -r requirements.txt --quiet
	@touch $@

install: venv/bin/activate

# ── Step 1: découpe hebdomadaire ──────────────────────────
output_weeks/.done: $(INPUT) venv/bin/activate
	$(PYTHON) src/week_split.py --input $(INPUT) --output output_weeks --tz $(TZ)
	@touch $@

# ── Step 2: extraction des pièces jointes ─────────────────
conversations/.done: output_weeks/.done
	$(PYTHON) src/extract_attachments.py
	@touch $@

# ── Step 3: transcription audio (GPU recommandé) ──────────
transcripts.xml: conversations/.done
	$(PYTHON) src/transcribe_audio.py

# ── Step 4: enrichissement XML ────────────────────────────
conversations_augmented/.done: transcripts.xml conversations/.done
	$(PYTHON) src/augment_xml.py
	@touch $@

# ── Step 5: index HTML tout-en-un ─────────────────────────
html index.html: conversations_augmented/.done
	$(PYTHON) src/generate_html.py

# ── Step 6: export XML final (optionnel) ──────────────────
xml conversations_final.xml: conversations_augmented/.done
	$(PYTHON) src/export_final_xml.py

# ── Nettoyage ─────────────────────────────────────────────
clean:
	rm -rf output_weeks attachments conversations conversations_augmented
	rm -f  transcripts.xml conversations_final.xml index.html

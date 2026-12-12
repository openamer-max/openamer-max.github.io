#!/usr/bin/env python3
"""Baut die Doku-, Academy- und Skills-Store-Seiten fuer openamer-max.github.io.

Quelle der Zahlen ist die lokale Installation - nichts wird geschaetzt:
  * Skills  -> $OPENAMER_HOME/skills/**/SKILL.md (Name, Kategorie, Beschreibung)
  * Tools   -> aus dem Werkzeug-Schema (config/tools_state) bzw. feste Angabe
  * Version -> openamer --version

Aufruf:  python build-docs.py
Ergebnis: docs/*.html, docs/api/skills-index.json, academy.html,
          skills-store.html, llms.txt, sitemap.xml
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("OPENAMER_HOME", Path.home() / "AppData/Local/openamer"))
SKILLS = HOME / "skills"
BASIS = "https://openamer-max.github.io"
HEUTE = dt.date.today().isoformat()


# --------------------------------------------------------------------------
# Daten einsammeln
# --------------------------------------------------------------------------

def version() -> str:
    try:
        out = subprocess.run(["openamer", "--version"], capture_output=True, text=True,
                             timeout=60).stdout
        m = re.search(r"v([\d.]+)", out)
        return m.group(1) if m else "aktuell"
    except Exception:                               # noqa: BLE001
        return "aktuell"


def lies_skills() -> list[dict]:
    eintraege = []
    if not SKILLS.is_dir():
        return eintraege
    for pfad in sorted(SKILLS.rglob("SKILL.md")):
        text = pfad.read_text(encoding="utf-8", errors="replace")
        name = pfad.parent.name
        beschr = ""
        m = re.search(r"^description:\s*(.+)$", text, re.MULTILINE)
        if m:
            beschr = m.group(1).strip().strip('"').strip("'")
        if not beschr:
            m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
            beschr = m.group(1).strip() if m else name
        rel = pfad.parent.relative_to(SKILLS)
        kategorie = rel.parts[0] if len(rel.parts) > 1 else "allgemein"
        eintraege.append({
            "name": name,
            "kategorie": kategorie,
            "beschreibung": beschr[:200],
            "pfad": str(rel).replace("\\", "/"),
        })
    return eintraege


# --------------------------------------------------------------------------
# Seiten-Geruest
# --------------------------------------------------------------------------

KOPF = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titel}</title>
<meta name="description" content="{beschreibung}">
<meta name="theme-color" content="#07080c">
<link rel="canonical" href="{canonical}">
<link rel="stylesheet" href="{praefix}assets/style.css">
<link rel="stylesheet" href="{praefix}assets/docs.css">
<link rel="icon" href="{praefix}favicon.ico">
</head>
<body class="doc-body">
<header class="nav doc-nav">
  <div class="wrap nav-inner">
    <a class="brand" href="{praefix}index.html"><img src="{praefix}assets/logo.png" alt="" width="28" height="28"> OpenAmer</a>
    <nav class="nav-links">
      <a href="{praefix}docs/index.html">Dokumentation</a>
      <a href="{praefix}skills-store.html">Skills</a>
      <a href="{praefix}academy.html">Academy</a>
      <a href="{praefix}index.html#download">Download</a>
    </nav>
  </div>
</header>
<main class="doc-main">
  <div class="wrap doc-wrap">
    <aside class="doc-side">{seitenleiste}</aside>
    <article class="doc-article">
{inhalt}
    </article>
  </div>
</main>
<footer class="doc-footer">
  <div class="wrap">
    <p>OpenAmer — lokal, privat, ehrlich. · <a href="{praefix}index.html">Startseite</a> · <a href="{praefix}impressum.html">Impressum</a> · <a href="{praefix}datenschutz.html">Datenschutz</a></p>
    <p class="doc-meta">Stand {datum} · Version {version} · erzeugt von build-docs.py</p>
  </div>
</footer>
</body>
</html>
"""

CSS = """/* Doku-Layout — ergaenzt assets/style.css */
.doc-nav .nav-inner { display: flex; align-items: center; justify-content: space-between; gap: 20px; }
.doc-nav .brand { display: inline-flex; align-items: center; gap: 10px; font-weight: 700; color: var(--text); text-decoration: none; }
.doc-nav .nav-links { display: flex; gap: 18px; flex-wrap: wrap; }
.doc-nav .nav-links a { color: var(--muted); text-decoration: none; font-size: 14px; }
.doc-nav .nav-links a:hover { color: var(--text); }
.doc-main { padding: 40px 0 80px; position: relative; z-index: 1; }
.doc-wrap { display: grid; grid-template-columns: 240px 1fr; gap: 40px; align-items: start; }
.doc-side { position: sticky; top: 84px; display: flex; flex-direction: column; gap: 4px; }
.doc-side .grp { font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); margin: 16px 0 6px; }
.doc-side a { color: var(--muted); text-decoration: none; font-size: 14px; padding: 6px 10px; border-radius: 8px; border: 1px solid transparent; }
.doc-side a:hover { color: var(--text); background: var(--surface); }
.doc-side a.aktiv { color: var(--text); background: var(--surface-2); border-color: var(--border); }
.doc-article { min-width: 0; }
.doc-article h1 { font-size: 34px; line-height: 1.2; margin-bottom: 10px; }
.doc-article h2 { font-size: 23px; margin: 34px 0 10px; }
.doc-article h3 { font-size: 17px; margin: 24px 0 8px; }
.doc-article p, .doc-article li { color: var(--muted); }
.doc-article p { margin: 10px 0; }
.doc-article ul, .doc-article ol { margin: 10px 0 10px 22px; display: flex; flex-direction: column; gap: 6px; }
.doc-article a { color: var(--accent); }
.doc-article code { font-family: var(--mono); font-size: 13px; background: var(--surface-2); border: 1px solid var(--border); padding: 2px 6px; border-radius: 6px; color: var(--text); }
.doc-article pre { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 16px; overflow-x: auto; margin: 14px 0; }
.doc-article pre code { background: none; border: 0; padding: 0; font-size: 13px; line-height: 1.6; display: block; }
.doc-lead { font-size: 18px; color: var(--text); opacity: .85; margin-bottom: 20px; }
.doc-note { border-left: 3px solid var(--accent); background: var(--surface); border-radius: 0 var(--radius-sm) var(--radius-sm) 0; padding: 12px 16px; margin: 16px 0; }
.doc-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 14px; margin: 18px 0; }
.doc-card { border: 1px solid var(--border); background: var(--surface); border-radius: var(--radius-sm); padding: 16px; }
.doc-card h3 { margin: 0 0 6px; color: var(--text); }
.doc-card p { margin: 0; font-size: 14px; }
.doc-card a { font-size: 14px; }
table.doc-tab { width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 14px; }
table.doc-tab th, table.doc-tab td { text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--border); }
table.doc-tab th { color: var(--text); font-weight: 600; }
table.doc-tab td { color: var(--muted); }
.doc-footer { border-top: 1px solid var(--border); padding: 26px 0; position: relative; z-index: 1; }
.doc-footer p { color: var(--muted); font-size: 13px; margin: 4px 0; }
.doc-footer a { color: var(--accent); }
.doc-search { width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); color: var(--text); font-family: inherit; margin-bottom: 10px; }
@media (max-width: 900px) { .doc-wrap { grid-template-columns: 1fr; } .doc-side { position: static; } }
"""

SEITEN = [
    ("index", "Dokumentation", "Übersicht", None),
    ("installation", "Installation", "Installation", None),
    ("schnellstart", "Schnellstart", "Schnellstart", None),
    ("cli", "CLI und Befehle", "CLI", None),
    ("konfiguration", "Konfiguration", "Konfiguration", None),
    ("modelle", "Modelle und Provider", "Modelle", None),
    ("skills", "Skills", "Skills", None),
    ("automatisierung", "Automatisierung", "Automatisierung", None),
    ("messaging", "Messaging", "Messaging", None),
]


def seitenleiste(aktiv: str, praefix: str) -> str:
    teile = ['<input class="doc-search" id="docFilter" placeholder="Seite filtern …" aria-label="Seite filtern">',
             '<div class="grp">Einstieg</div>']
    for slug, titel, kurz, _ in SEITEN[:3]:
        teile.append('<a href="%s" data-t="%s"%s>%s</a>' % (
            (praefix + "docs/index.html") if slug == "index" else (praefix + "docs/%s.html" % slug),
            titel.lower(),
            ' class="aktiv"' if slug == aktiv else "",
            titel))
    teile.append('<div class="grp">Bedienung</div>')
    for slug, titel, kurz, _ in SEITEN[3:]:
        teile.append('<a href="%s"%s>%s</a>' % (praefix + "docs/%s.html" % slug,
                                                ' class="aktiv"' if slug == aktiv else "", titel))
    teile.append('<div class="grp">Mehr</div>')
    teile.append('<a href="%sskills-store.html">Skills-Store</a>' % praefix)
    teile.append('<a href="%sacademy.html">Academy</a>' % praefix)
    teile.append('<a href="%sllms.txt">llms.txt</a>' % praefix)
    teile.append('<a href="%sdocs/api/skills-index.json">skills-index.json</a>' % praefix)
    return "\n      ".join(teile)


def seite(slug: str, titel: str, inhalt: str, beschreibung: str) -> str:
    if slug == "index":
        canonical = BASIS + "/docs/"
        praefix = "../"
    else:
        canonical = BASIS + "/docs/%s.html" % slug
        praefix = "../"
    seiten_titel = ("%s — OpenAmer Dokumentation" % titel) if slug != "index" else "Dokumentation — OpenAmer"
    return KOPF.format(titel=seiten_titel, beschreibung=beschreibung, canonical=canonical,
                       praefix=praefix, seitenleiste=seitenleiste(slug, praefix),
                       inhalt=inhalt, datum=HEUTE, version=VER)


VER = version()
SKILL_LISTE = lies_skills()
SKILL_ANZAHL = len(SKILL_LISTE)
# Automatisch aus Recherche erzeugte Notizen sind interne Notizen, kein
# oeffentliches Katalog-Material - sie werden gezaehlt, aber nicht gelistet.
INTERN = {"auto-generated"}
OEFFENTLICH = [s for s in SKILL_LISTE if s["kategorie"] not in INTERN]
ANZAHL_INTERN = SKILL_ANZAHL - len(OEFFENTLICH)
KATEGORIEN = {}
for s in OEFFENTLICH:
    KATEGORIEN.setdefault(s["kategorie"], []).append(s)
KAT_SORTIERT = sorted(KATEGORIEN.items(), key=lambda kv: -len(kv[1]))


def kurz(text: str, laenge: int = 120) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= laenge else text[:laenge].rstrip() + "…"


# --------------------------------------------------------------------------
# Inhalte
# --------------------------------------------------------------------------

INHALTE = {}

INHALTE["index"] = """
<h1>Dokumentation</h1>
<p class="doc-lead">OpenAmer ist ein persönlicher KI-Agent, der auf deinem eigenen Rechner läuft: er bedient Terminal, Browser und Desktop, merkt sich Zusammenhänge über Sitzungen hinweg, lernt durch Skills und arbeitet ohne Cloud-Zwang.</p>
<div class="doc-grid">
  <div class="doc-card"><h3>Neu hier?</h3><p>In zehn Minuten vom Download zum ersten echten Auftrag.</p><a href="schnellstart.html">Schnellstart →</a></div>
  <div class="doc-card"><h3>Installieren</h3><p>Windows, macOS, Linux, Android — jeweils mit den echten Voraussetzungen.</p><a href="installation.html">Installation →</a></div>
  <div class="doc-card"><h3>Modelle</h3><p>Lokal gratis, Cloud nur wenn nötig — inklusive Umschaltregeln.</p><a href="modelle.html">Modelle →</a></div>
  <div class="doc-card"><h3>Automatisieren</h3><p>Cron-Jobs, Delegation und Kanban für Arbeit ohne dich.</p><a href="automatisierung.html">Automatisierung →</a></div>
</div>
<h2>Was OpenAmer kann</h2>
<table class="doc-tab">
<tr><th>Bereich</th><th>Fähigkeit</th></tr>
<tr><td>Terminal</td><td>Befehle ausführen, Prozesse im Hintergrund, Ausgaben prüfen</td></tr>
<tr><td>Dateien</td><td>Lesen, schreiben, gezielt patchen, nach Inhalten suchen</td></tr>
<tr><td>Browser</td><td>Seiten öffnen, Formulare füllen, mit deiner echten Anmeldung arbeiten (CDP)</td></tr>
<tr><td>Desktop</td><td>Maus und Tastatur im Hintergrund steuern, ohne dir den Fokus zu klauen</td></tr>
<tr><td>Gedächtnis</td><td>Dauerhafte Notizen, Nutzerprofil, Volltextsuche in alten Sitzungen</td></tr>
<tr><td>Skills</td><td>{skills} gespeicherte Arbeitsabläufe, die bei Bedarf geladen werden</td></tr>
<tr><td>Automatisierung</td><td>Cron-Jobs, Unteragenten, Kanban-Board, Webhooks</td></tr>
<tr><td>Kanäle</td><td>Telegram, Discord, Slack, WhatsApp, Signal, E-Mail, SMS, Matrix und mehr</td></tr>
</table>
<div class="doc-note"><strong>Ehrlich bleibt ehrlich:</strong> Diese Doku beschreibt, was auf diesem Rechner tatsächlich installiert ist (Version {version}). Wenn eine Fähigkeit hier fehlt, ist sie entweder nicht installiert oder nicht geprüft — sie wird nicht erfunden.</div>
""".replace("{skills}", str(SKILL_ANZAHL)).replace("{version}", VER)

INHALTE["installation"] = """
<h1>Installation</h1>
<p class="doc-lead">Ein Befehl installiert alles: Python-Umgebung, Abhängigkeiten und den Starter.</p>
<h2>Windows</h2>
<pre><code># PowerShell
irm https://github.com/openamer-max/openamer/releases/latest/download/install.ps1 | iex</code></pre>
<h2>macOS und Linux</h2>
<pre><code>curl -fsSL https://raw.githubusercontent.com/openamer-max/openamer/main/scripts/install.sh | bash</code></pre>
<h2>Android</h2>
<p>Über <a href="../android.html">die Android-Anleitung</a> (Web-Hülle oder Termux).</p>
<h2>Voraussetzungen</h2>
<ul>
  <li>Windows 10/11, macOS 12+, eine verbreitete Linux-Distribution oder Android mit Termux</li>
  <li>8 GB RAM für kleine Modelle, 32 GB für 20B-Modelle mit Kontext</li>
  <li>Optional: <a href="https://ollama.com">Ollama</a> für lokale Modelle</li>
</ul>
<h2>Prüfen, ob es läuft</h2>
<pre><code>openamer --version
openamer doctor</code></pre>
<p><code>doctor</code> meldet fehlende Schlüssel und Abhängigkeiten. Erst wenn dort kein Fehler mehr steht, ist die Installation fertig.</p>
<h2>Aktualisieren</h2>
<pre><code>openamer update</code></pre>
"""

INHALTE["schnellstart"] = """
<h1>Schnellstart</h1>
<p class="doc-lead">Von null zum ersten erledigten Auftrag.</p>
<ol>
  <li><strong>Starten</strong><pre><code>openamer</code></pre></li>
  <li><strong>Modell wählen</strong><pre><code>openamer model</code></pre>Lokal (gratis) oder Cloud (stärker) — Details unter <a href="modelle.html">Modelle</a>.</li>
  <li><strong>Erster Auftrag</strong><pre><code>openamer chat -q "Wie gross ist der Ordner Downloads und was liegt drin?"</code></pre></li>
  <li><strong>Gedächtnis setzen</strong> — sag ihm, wer du bist und was er sich merken soll. Das landet in <code>MEMORY.md</code> und <code>USER.md</code>.</li>
  <li><strong>Wiederkehrende Aufgabe</strong><pre><code>openamer cron add "jeden Montag 9 Uhr: Backup prüfen"</code></pre></li>
</ol>
<div class="doc-note">Ein Auftrag pro Nachricht ist besser als fünf. OpenAmer arbeitet eine Aufgabe fertig, statt zehn anzufangen.</div>
<h2>Nützliche Startbefehle</h2>
<table class="doc-tab">
<tr><th>Befehl</th><th>Zweck</th></tr>
<tr><td><code>openamer</code></td><td>Chat im Terminal</td></tr>
<tr><td><code>openamer desktop</code></td><td>Grafische App</td></tr>
<tr><td><code>openamer dashboard</code></td><td>Verwaltung im Browser</td></tr>
<tr><td><code>openamer doctor</code></td><td>Gesundheitscheck</td></tr>
<tr><td><code>openamer tools</code></td><td>Werkzeuge an- und abschalten</td></tr>
</table>
"""

INHALTE["cli"] = """
<h1>CLI und Befehle</h1>
<p class="doc-lead">Alles, was die grafische App kann, kann die Kommandozeile auch — und mehr.</p>
<h2>Die wichtigsten Befehle</h2>
<table class="doc-tab">
<tr><th>Befehl</th><th>Was er tut</th></tr>
<tr><td><code>openamer</code></td><td>Interaktiver Chat</td></tr>
<tr><td><code>openamer chat -q "…"</code></td><td>Eine Frage, eine Antwort, dann Ende</td></tr>
<tr><td><code>openamer chat -m MODELL</code></td><td>Chat mit bestimmtem Modell</td></tr>
<tr><td><code>openamer setup</code></td><td>Einrichtungsassistent</td></tr>
<tr><td><code>openamer model</code></td><td>Provider und Modell wählen</td></tr>
<tr><td><code>openamer fallback list</code></td><td>Notkette zeigen</td></tr>
<tr><td><code>openamer config get model</code></td><td>Eine Einstellung lesen</td></tr>
<tr><td><code>openamer config set KEY WERT</code></td><td>Eine Einstellung schreiben</td></tr>
<tr><td><code>openamer doctor</code></td><td>Diagnose</td></tr>
<tr><td><code>openamer tools</code></td><td>Werkzeuge verwalten</td></tr>
<tr><td><code>openamer skills list</code></td><td>Installierte Skills zeigen</td></tr>
</table>
<h2>Befehle mitten im Chat</h2>
<table class="doc-tab">
<tr><th>Eingabe</th><th>Wirkung</th></tr>
<tr><td><code>/model lokal</code></td><td>auf das lokale Modell wechseln</td></tr>
<tr><td><code>/model stark</code></td><td>auf das Cloud-Modell wechseln</td></tr>
<tr><td><code>/new</code></td><td>neue Unterhaltung</td></tr>
<tr><td><code>/exit</code></td><td>beenden</td></tr>
</table>
<div class="doc-note">Ein Modellwechsel mitten in einer laufenden Antwort ist bewusst nicht möglich: er würde den Zwischenspeicher der Unterhaltung zerstören und die Kosten vervielfachen.</div>
"""

INHALTE["konfiguration"] = """
<h1>Konfiguration</h1>
<p class="doc-lead">Zwei Dateien, klare Trennung: Einstellungen in <code>config.yaml</code>, Geheimnisse in <code>.env</code>.</p>
<h2>Wo liegt was</h2>
<pre><code>%LOCALAPPDATA%\\openamer\\config.yaml   # Einstellungen (keine Schlüssel)
%LOCALAPPDATA%\\openamer\\.env          # nur API-Schlüssel
%LOCALAPPDATA%\\openamer\\skills\\       # Skills
%LOCALAPPDATA%\\openamer\\state.db      # Sitzungen (SQLite + Volltextsuche)
%LOCALAPPDATA%\\openamer\\logs\\        # Protokolle</code></pre>
<h2>Ändern — immer über den Befehl</h2>
<pre><code>openamer config get model
openamer config set delegation.provider ollama-cloud
openamer config set delegation.model deepseek-v4.1-flash:1017</code></pre>
<div class="doc-note">Die Datei niemals von Hand umbauen: eine falsche Einrückung macht die laufende Installation unbrauchbar. <code>openamer config set</code> prüft den Schlüssel und schreibt sauber.</div>
<h2>Wichtige Bereiche</h2>
<table class="doc-tab">
<tr><th>Schlüssel</th><th>Bedeutung</th></tr>
<tr><td><code>model.provider</code></td><td>aktiver Anbieter</td></tr>
<tr><td><code>model.default</code></td><td>Standardmodell</td></tr>
<tr><td><code>model.aliases.&lt;name&gt;</code></td><td>Kurznamen für schnelles Umschalten</td></tr>
<tr><td><code>delegation.provider</code> / <code>.model</code></td><td>Modell für Unteragenten</td></tr>
<tr><td><code>fallback_providers</code></td><td>Notkette bei Ausfall</td></tr>
<tr><td><code>tools.*</code></td><td>Werkzeuge ein- und ausschalten</td></tr>
</table>
<h2>Sichern und prüfen</h2>
<pre><code>openamer config check
openamer config migrate</code></pre>
"""

INHALTE["modelle"] = """
<h1>Modelle und Provider</h1>
<p class="doc-lead">Lokal zuerst, Cloud nur wenn es nötig ist — und Ausfall bricht nie ab.</p>
<h2>Das Drei-Ebenen-Prinzip</h2>
<table class="doc-tab">
<tr><th>Ebene</th><th>Zweck</th></tr>
<tr><td>Standard</td><td>Lokales Modell: kostenlos, privat, reicht für Routine</td></tr>
<tr><td>Unteragenten</td><td>Dürfen auf ein stärkeres Cloud-Modell zeigen — schwere Denkarbeit läuft dort</td></tr>
<tr><td>Notkette</td><td>Fällt der Standard aus, übernimmt automatisch der nächste Eintrag</td></tr>
</table>
<h2>Einrichten</h2>
<pre><code># lokal als Standard
openamer config set model.provider "custom:local-(localhost:11434)"
openamer config set model.default "gpt-oss:20b"
openamer config set model.base_url "http://localhost:11434/v1"

# Unteragenten in die Cloud
openamer config set delegation.provider "ollama-cloud"
openamer config set delegation.model "deepseek-v4.1-flash:1017"

# Kurznamen zum Umschalten
openamer config set model.aliases.lokal "custom:local-(localhost:11434)/gpt-oss:20b"
openamer config set model.aliases.stark "ollama-cloud/deepseek-v4.1-flash:1017"</code></pre>
<h2>Umschalten im Chat</h2>
<pre><code>/model lokal     # gratis, lokal
/model stark     # stärker, Cloud</code></pre>
<h2>Was auf welches Gerät passt</h2>
<p>Welche Modellgröße zu deinem Rechner passt, rechnet der <a href="../geraetepass/">Gerätepass</a> aus — mit echten Werten für Arbeitsspeicher und Grafikkarte.</p>
<div class="doc-note">Lokale Modelle brauchen beim ersten Aufruf Zeit: ein 20B-Modell mit 13 GB lädt auf einer 8-GB-Grafikkarte in drei bis vier Minuten, danach antwortet es in Sekunden.</div>
"""

INHALTE["skills"] = """
<h1>Skills</h1>
<p class="doc-lead">{anzahl} gespeicherte Arbeitsabläufe — OpenAmer lädt sie bei Bedarf, statt alles im Kopf zu halten.</p>
<h2>Was ein Skill ist</h2>
<p>Ein Skill ist eine Anleitung in Markdown: wann er gilt, welche Befehle in welcher Reihenfolge laufen und welche Fallstricke es gibt. Beim Start stehen nur Name und Beschreibung im Kontext; der Inhalt wird erst geladen, wenn die Aufgabe dazu passt.</p>
<h2>Aufbau</h2>
<pre><code>---
name: backup-pruefen
description: "Use when checking whether backups really ran."
---

# Backup prüfen
1. Letztes Änderungsdatum der Sicherung lesen
2. Größe mit dem Vortag vergleichen
3. Ergebnis als eine Zeile melden</code></pre>
<h2>Verwalten</h2>
<pre><code>openamer skills list
openamer skills show &lt;name&gt;</code></pre>
<h2>Kategorien auf diesem Rechner</h2>
<table class="doc-tab">
<tr><th>Kategorie</th><th>Skills</th></tr>
{kategorien}
</table>
<p>Die vollständige Liste steht im <a href="../skills-store.html">Skills-Store</a> und maschinenlesbar in <a href="api/skills-index.json">skills-index.json</a>.</p>
"""

INHALTE["automatisierung"] = """
<h1>Automatisierung</h1>
<p class="doc-lead">Drei Werkzeuge für Arbeit ohne dich: Cron, Unteragenten, Kanban.</p>
<h2>Cron — wiederkehrende Aufgaben</h2>
<pre><code>openamer cron list
openamer cron add "jeden Tag 8 Uhr: Systemstatus melden" --schedule "0 8 * * *"</code></pre>
<p>Ein Cron-Job kann ein reines Skript sein (kostet kein Modell) oder eine Agent-Aufgabe. Skript-Jobs melden genau eine Zeile — und schweigen, wenn es nichts zu sagen gibt.</p>
<h2>Unteragenten — parallele Arbeit</h2>
<p>Für schwere Teilaufgaben startet OpenAmer isolierte Unteragenten. Sie sehen nur ihr eigenes Ziel, haben ein eigenes Terminal und geben am Ende eine Zusammenfassung zurück. Damit bleibt der Hauptkontext sauber.</p>
<h2>Kanban — Aufgaben über Sitzungen hinweg</h2>
<p>Ein dauerhaftes Board in SQLite. Aufgaben wandern von <em>offen</em> nach <em>läuft</em>, <em>blockiert</em> und <em>fertig</em> — jeder Schritt mit Notiz. So überlebt Arbeit einen Neustart.</p>
<h2>Regeln, die Ärger vermeiden</h2>
<ul>
  <li>Zeiten versetzen: mehrere Browser-Jobs gleichzeitig blockieren sich.</li>
  <li>Ein Job, eine Aufgabe — dann ist im Protokoll klar, was kaputt ist.</li>
  <li>Deckel setzen: 20 Anfragen pro Tag statt „so viele wie möglich“.</li>
  <li>Nichts als Erfolg melden, was nicht geprüft wurde.</li>
</ul>
"""

INHALTE["messaging"] = """
<h1>Messaging</h1>
<p class="doc-lead">Derselbe Agent, derselbe Werkzeugkasten — auf dem Kanal, den du ohnehin offen hast.</p>
<h2>Kanäle</h2>
<p>Telegram, Discord, Slack, WhatsApp, Signal, E-Mail, SMS, Matrix, Mattermost, Home Assistant, Microsoft Teams, Webhooks und jeder OpenAI-kompatible Client.</p>
<h2>Einrichten</h2>
<pre><code>openamer gateway
openamer channels list</code></pre>
<p>Jeder Kanal braucht seine eigenen Zugangsdaten. Sie gehören in <code>.env</code>, nie in <code>config.yaml</code> und nie in ein Protokoll.</p>
<h2>Was im Chat gilt</h2>
<ul>
  <li>Ein Auftrag pro Nachricht, dann warten.</li>
  <li>Der Agent antwortet knapp, wenn du knapp schreibst.</li>
  <li>Dateien und Bilder können direkt angehängt werden.</li>
</ul>
<div class="doc-note">Auf WhatsApp gilt: nur der Chat mit dir selbst ist ein Befehlskanal. Alles andere wird nicht als Auftrag behandelt.</div>
"""


def baue_docs() -> None:
    ziel = SITE / "docs"
    ziel.mkdir(exist_ok=True)
    (SITE / "assets").mkdir(exist_ok=True)
    (SITE / "assets" / "docs.css").write_text(CSS, encoding="utf-8")

    for slug, titel, _kurz, _ in SEITEN:
        inhalt = INHALTE[slug]
        if "{kategorien}" in inhalt:
            zeilen = "\n".join(
                "<tr><td>%s</td><td>%d</td></tr>" % (html.escape(k), len(v))
                for k, v in KAT_SORTIERT)
            inhalt = inhalt.replace("{kategorien}", zeilen)
        inhalt = inhalt.replace("{anzahl}", str(SKILL_ANZAHL))
        datei = (ziel / "index.html") if slug == "index" else (ziel / ("%s.html" % slug))
        datei.write_text(seite(slug, titel, inhalt, "%s — OpenAmer Dokumentation" % titel),
                         encoding="utf-8")
        print("docs/%-18s %6d B" % (datei.name, len(datei.read_text(encoding='utf-8'))))


def baue_skills_store() -> None:
    karten = []
    for kategorie, eintraege in KAT_SORTIERT:
        posten = "".join(
            '<li><code>%s</code> — %s</li>' % (html.escape(s["name"]), html.escape(kurz(s["beschreibung"])))
            for s in sorted(eintraege, key=lambda x: x["name"]))
        karten.append(
            '<section class="doc-card" style="margin:14px 0"><h3>%s <span style="color:var(--muted);font-weight:400">(%d)</span></h3>'
            '<ul style="margin:10px 0 0 18px;display:flex;flex-direction:column;gap:5px">%s</ul></section>'
            % (html.escape(kategorie), len(eintraege), posten))

    inhalt = """
<h1>Skills-Store</h1>
<p class="doc-lead">%d Skills von %d installierten, nach Kategorien. Maschinenlesbar als <a href="docs/api/skills-index.json">skills-index.json</a>.</p>
<input class="doc-search" id="skillFilter" placeholder="Skill suchen …" aria-label="Skill suchen">
<p class="doc-meta">Tipp: <code>openamer skills show &lt;name&gt;</code> zeigt den vollen Inhalt. %s</p>
%s
""" % (len(OEFFENTLICH), SKILL_ANZAHL,
       ("Nicht gelistet: %d automatisch aus Recherche erzeugte Notizen." % ANZAHL_INTERN)
       if ANZAHL_INTERN else "", "\n".join(karten))

    html_text = KOPF.format(
        titel="Skills-Store — OpenAmer", beschreibung="Alle installierten OpenAmer-Skills nach Kategorie.",
        canonical=BASIS + "/skills-store.html", praefix="",
        seitenleiste=seitenleiste("store", ""), inhalt=inhalt, datum=HEUTE, version=VER)
    html_text = html_text.replace("</body>", """
<script>
const f=document.getElementById('skillFilter');
if(f){f.addEventListener('input',()=>{const q=f.value.toLowerCase();
 document.querySelectorAll('.doc-card').forEach(c=>{let hit=false;
  c.querySelectorAll('li').forEach(li=>{const m=li.textContent.toLowerCase().includes(q);
   li.style.display=m?'':'none'; if(m)hit=true;});
  c.style.display=(hit||!q)?'':'none';});});}
</script>
</body>""")
    (SITE / "skills-store.html").write_text(html_text, encoding="utf-8")
    print("skills-store.html  %6d B" % len(html_text))


def baue_academy() -> None:
    inhalt = """
<h1>Academy</h1>
<p class="doc-lead">Lernpfade statt Handbuch von vorne bis hinten. Such dir die Spur, die zu deinem Ziel passt.</p>
<div class="doc-grid">
  <div class="doc-card"><h3>Spur 1 — Alltag</h3><p>Für Menschen, die Zeit zurückgewinnen wollen: Ordner aufräumen, Rechnungen finden, E-Mails zusammenfassen, Erinnerungen.</p><a href="docs/schnellstart.html">Start →</a></div>
  <div class="doc-card"><h3>Spur 2 — Büro</h3><p>Dokumente, Tabellen, Präsentationen, wiederkehrende Berichte. Alles, was nach Feierabend noch offen ist.</p><a href="docs/automatisierung.html">Automatisieren →</a></div>
  <div class="doc-card"><h3>Spur 3 — Technik</h3><p>Modelle einrichten, Provider, Notketten, eigene Skills, Cron-Jobs und Unteragenten.</p><a href="docs/modelle.html">Modelle →</a></div>
  <div class="doc-card"><h3>Spur 4 — Bauen</h3><p>Eigene Werkzeuge, Plugins und Skills schreiben; den Agenten an die eigene Umgebung anpassen.</p><a href="skills-store.html">Skills-Store →</a></div>
</div>
<h2>Die vier Grundsätze</h2>
<ol>
  <li><strong>Ein Auftrag, ein Ergebnis.</strong> Lieber eine Aufgabe fertig als zehn angefangen.</li>
  <li><strong>Messen statt glauben.</strong> Jede Behauptung braucht eine Ausgabe, einen Screenshot oder eine Zahl.</li>
  <li><strong>Lokal zuerst.</strong> Was gratis und privat geht, geht nicht in die Cloud.</li>
  <li><strong>Nachfragen ist erlaubt.</strong> Bei Passwörtern, Zahlungen und irreversiblem Löschen entscheidest du.</li>
</ol>
<h2>Erste Übungen</h2>
<table class="doc-tab">
<tr><th>Aufgabe</th><th>Lernziel</th></tr>
<tr><td>„Räum den Downloads-Ordner auf“</td><td>Dateien, Regeln, Rückfrage vor dem Löschen</td></tr>
<tr><td>„Fass mir die letzten Sitzungen zusammen“</td><td>Gedächtnis und Volltextsuche</td></tr>
<tr><td>„Jeden Morgen 7 Uhr: Wetter und Termine“</td><td>Cron-Jobs</td></tr>
<tr><td>„Schreib einen Skill für deine Backup-Prüfung“</td><td>Skills selbst erzeugen</td></tr>
</table>
"""
    text = KOPF.format(titel="Academy — OpenAmer", beschreibung="Lernpfade für OpenAmer: Alltag, Büro, Technik, Bauen.",
                       canonical=BASIS + "/academy.html", praefix="",
                       seitenleiste=seitenleiste("academy", ""), inhalt=inhalt, datum=HEUTE, version=VER)
    (SITE / "academy.html").write_text(text, encoding="utf-8")
    print("academy.html       %6d B" % len(text))


def baue_llms_txt() -> None:
    zeilen = [
        "# OpenAmer",
        "",
        "> OpenAmer ist ein persönlicher KI-Agent, der lokal auf dem eigenen Rechner läuft: "
        "Terminal, Browser und Desktop unter Kontrolle, dauerhaftes Gedächtnis, %d Skills, "
        "Cron-Jobs, Unteragenten und Chat-Kanäle von Telegram bis WhatsApp. "
        "Standardmässig lokal und kostenlos, Cloud-Modelle nur wenn eine Aufgabe es verlangt." % SKILL_ANZAHL,
        "",
        "Website: %s/" % BASIS,
        "Quellcode: https://github.com/openamer-max/openamer",
        "Modelle: https://huggingface.co/openamer-max",
        "Stand: %s · Version %s" % (HEUTE, VER),
        "",
        "## Dokumentation",
    ]
    for slug, titel, _k, _ in SEITEN:
        link = BASIS + "/docs/" if slug == "index" else BASIS + "/docs/%s.html" % slug
        zeilen.append("- [%s](%s)" % (titel, link))
    zeilen += [
        "- [Skills-Store](%s/skills-store.html): alle %d Skills nach Kategorie" % (BASIS, SKILL_ANZAHL),
        "- [Academy](%s/academy.html): vier Lernpfade" % BASIS,
        "- [Gerätepass](%s/geraetepass/): welches Modell auf welches Gerät passt" % BASIS,
        "",
        "## Maschinenlesbar",
        "- [skills-index.json](%s/docs/api/skills-index.json): Name, Kategorie und Beschreibung jedes Skills" % BASIS,
        "- [sitemap.xml](%s/sitemap.xml)" % BASIS,
        "",
        "## Fähigkeiten",
        "Terminal, Dateien, Browser (echte Anmeldung über CDP), Desktop-Steuerung im Hintergrund, "
        "Bildschirmverständnis, Sprache, Gedächtnis, Skills, Cron, Unteragenten, Kanban, Webhooks, "
        "MCP-Werkzeuge und Chat-Kanäle (Telegram, Discord, Slack, WhatsApp, Signal, E-Mail, SMS, Matrix, Teams).",
        "",
        "## Kategorien der Skills",
    ]
    for kategorie, eintraege in KAT_SORTIERT:
        zeilen.append("- %s: %d" % (kategorie, len(eintraege)))
    zeilen += [
        "",
        "## Grenzen",
        "Kein Modellwechsel mitten in einer laufenden Antwort (zerstört den Zwischenspeicher). "
        "Passwörter, Zahlungen und endgültiges Löschen entscheidet der Mensch. "
        "Zahlen auf dieser Seite stammen aus der laufenden Installation, nicht aus Schätzungen.",
        "",
    ]
    (SITE / "llms.txt").write_text("\n".join(zeilen), encoding="utf-8")
    print("llms.txt           %6d B" % len("\n".join(zeilen)))


def baue_skills_index() -> None:
    ziel = SITE / "docs" / "api"
    ziel.mkdir(parents=True, exist_ok=True)
    daten = {
        "stand": HEUTE,
        "version": VER,
        "anzahl": SKILL_ANZAHL,
        "oeffentlich": len(OEFFENTLICH),
        "kategorien": {k: len(v) for k, v in KAT_SORTIERT},
        "skills": [dict(s, beschreibung=kurz(s["beschreibung"]),
                        intern=(s["kategorie"] in INTERN))
                   for s in SKILL_LISTE],
    }
    text = json.dumps(daten, ensure_ascii=False, indent=1)
    (ziel / "skills-index.json").write_text(text, encoding="utf-8")
    print("skills-index.json  %6d B" % len(text))


def baue_sitemap() -> None:
    seiten = ["/", "/installation.html", "/consulting.html", "/android.html", "/kontext.html",
              "/impressum.html", "/datenschutz.html", "/geraetepass/", "/app/", "/info/",
              "/demo/", "/academy.html", "/skills-store.html",
              "/docs/"] + ["/docs/%s.html" % s for s, _t, _k, _ in SEITEN if s != "index"]
    heute = HEUTE
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in seiten:
        prio = "1.0" if p == "/" else ("0.8" if p.startswith("/docs") else "0.6")
        xml.append("  <url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>"
                   % (BASIS, p, heute, prio))
    xml.append("</urlset>")
    text = "\n".join(xml) + "\n"
    (SITE / "sitemap.xml").write_text(text, encoding="utf-8")
    print("sitemap.xml        %6d B (%d URLs)" % (len(text), len(seiten)))


if __name__ == "__main__":
    print("Skills gefunden:", SKILL_ANZAHL, "| Version:", VER)
    baue_docs()
    baue_skills_store()
    baue_academy()
    baue_llms_txt()
    baue_skills_index()
    baue_sitemap()
    print("fertig")

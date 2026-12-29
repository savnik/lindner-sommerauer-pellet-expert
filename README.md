# lindner-sommerauer-pellet-expert

**This project is not affiliated with, endorsed by, or supported by Lindner &
Sommerauer.** It is an independent, community-maintained Claude Code skill
that reads the publicly available documentation for their pellet boilers.
It comes with no warranty of any kind. For anything that affects safety,
warranty, or the operation of your boiler, the official manual and an
authorised technician take precedence over anything this skill says.

## What it is

A Claude Code plugin marketplace with one plugin, `pellet-expert`, containing
a skill that answers questions about Lindner & Sommerauer wood pellet boilers
(SL and SL-P range): troubleshooting, error codes, controller parameters,
hydraulic integration, buffer and return temperature, and commissioning.

The skill answers only from the documents it has been given. Where the
documents are silent it says so instead of guessing.

## Who it is for

Owners and installers of a Lindner & Sommerauer pellet system who want a
second reading of the manual, a way to work out which parameter does what,
or help describing a problem before calling a technician.

## It learns your installation, privately

The plugin itself contains only common knowledge taken from the manufacturer's
documents. What is particular to your system (model, firmware, buffer and
sensor layout, the values actually set, errors and maintenance) goes into an
installation record: a plain Markdown file at `pellet-installations/<label>.md`
in your own working directory. The skill reads it before answering, proposes
additions as you talk, and writes only when you say yes.

The record stays on your machine. It is never sent anywhere by the plugin and
nothing from it is ever added to this repository. It is meant to hold no
names, addresses or serial numbers. You can read, edit or delete it at any time.

## Service logbook and consumption

The `logbog` skill keeps a private logbook next to the record, at
`pellet-installations/logbog/<label>.md`: maintenance actually done, a
maintenance plan by time or operating hours (intervals from the manual and
TRVB H 118, or shorter ones you choose), counter readings and pellet fills.
Ask "what needs doing on the boiler" or "how much have we used this season".
Every figure comes from a small local script, so nothing is estimated by the
model; a forecast from your own history may shorten an interval from the
manual, never lengthen it. Same rules as the record: written only on a yes, no
names, stays on your machine.

## Dashboard

Type `/pellet-expert:dashboard` to see the logbook as one page: next fill,
when the store runs empty, kg per day, the ash drawer, faults, the store level
since the last fill, rates between readings as steps, the service plan. The
page is built by a local script from the logbook script's own figures. It is
published as one private Artifact in your own claude.ai account. The first run
creates it and saves its link in
`pellet-installations/logbog/<label>.dashboard.json`, and every later run
updates that same Artifact. The page has figures only: no notes, no address,
no position. Without the Artifact tool it opens as a local file instead.
With degree days set up, it can also use a 15-day weather forecast
(Open-Meteo, after your yes) to date the next fill by the weather; measured
data is drawn solid and forecasts hatched.

## Phone widget

Type `/pellet-expert:widget` for an iPhone or iPad widget with the next fill
date, sacks left, consumption, the ash drawer, overdue service tasks and the
latest fault. It is one private Artifact in your own claude.ai account, with
its link saved in `pellet-installations/logbog/<label>.widget.json`. The phone
cannot read your logbook: run the command again after new readings. It needs
iOS 26.4 or later and the Claude app. There is no Android version.

## Status: beta

Version 0.1.0 is the first public release and an early beta. The references cover the SL-P 8/12/15/25
operating manual (Modell 2008), the SL-P installation manual (05-2009) and a
few supporting sheets, in the manufacturer's German. The skill checks for
danger signals first, never assumes your model, cites the document and page
for every product fact, and says so when the documents are silent. 39
uncertain readings are still open in `verification.md`, and the evals have not
been run as a full set. Treat its answers as a second reading of the manual,
not as a replacement for it.

Maintained by Peter Savnik in spare time. Issues and corrections welcome;
response time is best-effort.

## Install

```
/plugin marketplace add savnik/lindner-sommerauer-pellet-expert
/plugin install pellet-expert@savnik
```

Submitted to Anthropic's community marketplace on 2026-09-22. Once listed,
it can also be installed with:

```
/plugin marketplace add anthropics/claude-plugins-community
/plugin install pellet-expert@claude-community
```

For a local checkout:

```
/plugin marketplace add ./lindner-sommerauer-pellet-expert
/plugin install pellet-expert@savnik
```

## Layout

- `plugins/pellet-expert/` — the plugin users install
- `.claude/skills/` — development tooling; never installed for users
- `evals/` — frozen evaluation questions per set, with fictional fixtures; `evals/unit/` holds unit tests for the logbook script

## Licence

Code is MIT. Prose (skill text, reference files, evals, this README) is
CC BY 4.0. See `LICENSE`.

## Report a problem

Say that an answer was wrong, or type `/pellet-expert:feedback`. The skill
drafts a GitHub issue from the conversation, shows you the exact text, and
posts it only when you say yes, from your own GitHub account. Issues are
public; the skill leaves out personal details and your installation record.
You can also open an issue directly:
https://github.com/savnik/lindner-sommerauer-pellet-expert/issues/new/choose

## Privacy

The plugin collects nothing and sends nothing. The only things it stores are an
installation record and a logbook you ask for, on your own machine. See [PRIVACY.md](PRIVACY.md).

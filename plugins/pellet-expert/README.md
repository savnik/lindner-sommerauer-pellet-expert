# pellet-expert

**Not affiliated with, endorsed by, or supported by Lindner & Sommerauer.** An
independent Claude Code skill built from the publicly available documentation
for their SL-P pellet boilers. No warranty. The official manual and an
authorised technician take precedence over anything this skill says.

## What it does

Answers questions about Lindner & Sommerauer SL-P 8/12/15/25 wood pellet
boilers: error messages, controller menus and parameters, hydraulic
integration, buffer and return temperature, commissioning, cleaning. Every
product fact is cited to the manual's chapter and page. Where the documents
are silent or contradict themselves, it says so instead of guessing.

It checks for danger signals before anything else, and it never helps bypass
a safety device or change the settings the manual marks as not to be changed.

## It learns your installation, privately

The skill reads an installation record at `pellet-installations/<label>.md`
in your working directory before answering, and offers to add what a
conversation establishes. It writes only when you say yes, records no names,
addresses or serial numbers, and never sends anything anywhere. Copy
`skills/lindner-sommerauer/templates/installation-record.md` to start one, or
let the skill offer.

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

## Install

```
/plugin marketplace add savnik/lindner-sommerauer-pellet-expert
/plugin install pellet-expert@savnik
```

Then ask about your boiler in plain language. The skill triggers on the
manufacturer's name, the model designations, or the topics above.

## Coverage and status

Beta. References cover the operating manual for firmware 080325.1, the
installation manual (05-2009) and a few supporting sheets, in the
manufacturer's German. Field observations from one controller on firmware
080325.4 are marked as such. See the repository for the verification log,
evals and changelog: https://github.com/savnik/lindner-sommerauer-pellet-expert

## Licence

Code MIT, prose CC BY 4.0. See LICENSE.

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

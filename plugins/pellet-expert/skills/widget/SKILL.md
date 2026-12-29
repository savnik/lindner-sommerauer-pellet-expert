---
name: widget
description: "Create or update the owner's iPhone/iPad widget for the pellet boiler: next fill date, sacks left, kg per day, when the store is empty, ash drawer, service tasks and latest fault, from the owner's own logbook. One private claude.ai Artifact, updated in place. Use when the owner invokes /pellet-expert:widget, or asks for the pellet widget on the phone, or to update it (\"opdatér widgetten\", \"vis pillefyret på telefonen\", \"pellet widget\"). All figures come from the logbook script."
---

# Pellet boiler phone widget

The widget is a small Home Screen and Lock Screen view of the logbook. Each
logbook has exactly **one** widget Artifact. The phone cannot read the logbook,
so it shows the figures of the last update; between updates it counts down the
days and follows the forecast by itself.

The `logbog` skill's rules apply: its data handling, its safety section and
"Numbers come from the script, never from you".

## What leaves the machine

Like the `dashboard` skill, this uploads to the owner's own claude.ai account
as a private Artifact. Running the command is the owner's request to do that.

- `data.json` holds only figures and dates from `logbog.py`, short task names,
  the latest F-code and the link to the owner's dashboard. No Note column, no
  installation record, no address, no grid-square id, no file paths.
  `widget.py` builds it that way. Never add anything to it by hand.
- The Artifact stays private. Never share it or change who can see it.
- The first time, before creating it, say in one or two lines what is uploaded
  and where, and that values on the Lock Screen can be read on a locked phone.

## Steps

1. **Find the logbook** as the `logbog` skill does
   (`pellet-installations/logbog/<label>.md`). With several, ask which one.
2. **Fetch degree days and the forecast** exactly as step 2 of the `dashboard`
   skill does, with the same consent rules.
3. **Build the files.** From the working directory run:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/logbog/scripts/widget.py" \
     pellet-installations/logbog/<label>.md \
     --out pellet-installations/logbog/<label>-widget
   ```

   Add `--graddage` and `--graddage-prognose` with the CSV files that exist,
   as for the dashboard, and `--dashboard-url` with the link in
   `<label>.dashboard.json` when there is one: a tap on the store opens it.
   Exit code 1 means the logbook has errors: show them and publish nothing.
4. **Find the saved link** in `pellet-installations/logbog/<label>.widget.json`
   (`{"artifact_url": "https://claude.ai/..."}`).
5. **A link is saved: update that Artifact.** Read the live version first
   (its file list, and its `widget.js`).
   - `widget.js` is the same as the built one: publish `data.json` alone, as a
     new version of that Artifact. Every other file stays.
   - It differs: the plugin's design is newer, or the owner changed the widget
     in another chat. Say which files differ and ask before replacing it. On a
     no, publish `data.json` alone. On a yes, follow "To change a widget" in
     the `iphone-widget-builder` skill.
   - The Artifact no longer exists: say so, and create a new one only on a yes.
6. **No link is saved: create the widget once.** Ask first whether the phone
   is an iPhone or iPad; there is no Android version. Load the
   `iphone-widget-builder` skill and follow it from its step 3 (check, review,
   `--page`, publish) with the folder from step 3 here. The design is
   finished: change nothing in `widget.js` unless a check fails. Without that
   skill, or without a tool that makes an Artifact from a type, create nothing
   and say that this session cannot make widgets. Save the returned link in
   `<label>.widget.json`, then pass on the skill's own instructions for
   placing the widget on the phone.
7. **Answer briefly**: the next fill date, sacks left and any overdue task, as
   `data.json` has them. Mark the forecast as approximate. Close with: "Den
   officielle manual og en autoriseret tekniker går forud." (English owner:
   "The official manual and an authorised technician take precedence.")

## Never

- Never compute, round or edit a figure in `data.json` by hand.
- Never create a second widget for the same logbook while a link is saved.
- Never present the widget as live boiler data or as an alarm. It shows the
  logbook, not the boiler, and a fault shows only once it has been logged.

---
name: dashboard
description: "Update and show the pellet boiler dashboard for the owner's own logbook as one claude.ai Artifact that is updated in place every time, never a new one. Use when the owner invokes /pellet-expert:dashboard, or asks to see, update, refresh or open the dashboard (\"vis dashboardet\", \"opdatér dashboardet\", \"show the pellet dashboard\"). All figures come from the logbook script."
---

# Pellet boiler dashboard

One command: rebuild the dashboard from the logbook and show it. Each logbook
has exactly **one** Artifact. The first run creates it and saves its link
locally. Every later run updates that same Artifact. Over time there is one
dashboard, not many.

The `logbog` skill's rules apply: its data handling, its safety section and
"Numbers come from the script, never from you".

## What leaves the machine

This skill is the plugin's exception to "nothing leaves the machine". It
uploads the generated page to the owner's own claude.ai account as a private
Artifact. Running the command is the owner's request to do that.

- The page holds only figures copied from `logbog.py`, plus the task names of
  the service plan and the F-codes. It holds no Note column, no installation
  record, no address, no 10 km grid-square id and no file paths.
  `dashboard.py` builds it that way. Never add anything to the page by hand.
- The Artifact stays private. Never share it, change who can see it or pin it
  unless the owner asks.
- Degree days (step 2) go from DMI to the local CSV, not the other way: the
  fetch sends the grid-square id and dates, nothing from the logbook.
- The first time, before publishing, say in one or two lines what is uploaded
  and where (as above). After that, do not repeat it.

## Steps

1. **Find the logbook** as the `logbog` skill does
   (`pellet-installations/logbog/<label>.md`). With several logbooks, ask
   which one. Never blend two.
2. **Build the page.** From the working directory run:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/logbog/scripts/dashboard.py" \
     pellet-installations/logbog/<label>.md \
     --out pellet-installations/logbog/<label>-dashboard.html
   ```

   Add `--graddage pellet-installations/logbog/graddage.csv` when that file
   exists. (If `CLAUDE_PLUGIN_ROOT` is not set, the scripts are in the
   `logbog` skill's `scripts/` directory.)

   **Degree days first.** When `pellet-installations/graddage.json` exists
   (the owner has set up degree days once, with consent), fetch the missing
   days before building, without asking:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/logbog/scripts/graddage.py" hent
   ```

   Running the dashboard command is the owner's request for this fetch. It
   sends only the 10 km grid-square id and a date range to DMI, as at setup.
   Say in one line how many days were fetched. If the fetch fails (no
   network, DMI down), build the page anyway and say which days are missing.
   When `graddage.json` does not exist, do not set it up here: that needs the
   address and its own yes, through the `logbog` skill. Mention once that
   degree days can be set up there. Today is never fetched; DMI's value for a
   day is complete only the day after, so the newest step usually has none.

   Exit code 1 means the logbook has errors. Show them, offer correcting rows
   as the `logbog` skill does, and stop. Publish nothing.
3. **Find the saved link** in `pellet-installations/logbog/<label>.dashboard.json`
   (`{"artifact_url": "https://claude.ai/..."}`).
4. **A link is saved: update that Artifact.** Call the Artifact tool with
   `action: "read"` and that `url`. Then publish with `file_path` set to the
   HTML file from step 2 and the same `url`. Pass no `icon`. If the read is
   refused and hands you the live version, publish again with the same `url`
   and the new file. The page is regenerated as a whole, so nothing in the
   live version needs to be merged.
   - If the Artifact no longer exists (deleted, or the link does not open),
     say so and ask whether to create a new one. Create it only on a yes,
     then overwrite the saved link.
   - Never publish without `url` while a link is saved. That would make a
     second dashboard.
5. **No link is saved: create the Artifact once.** Say what is uploaded (see
   above). Then publish the HTML file as a plain page with `icon: "chart"`,
   a one-sentence Danish `description`, and no `type_url` (the page is
   complete as it is). Write the returned link to
   `pellet-installations/logbog/<label>.dashboard.json` and tell the owner
   that this small file holds the link, and that deleting it makes the next
   run create a new dashboard.
6. **Answer briefly.** Give the link and the headline figures as the page
   shows them: next fill, store empty, kg/day, ash drawer, faults with MTBF
   and its number of intervals. Mark the forecasts as approximate. The level
   is estimated on the sack scale, and consumption follows the weather. Close
   with: "Den officielle manual og en autoriseret tekniker går forud."
   (English owner: "The official manual and an authorised technician take
   precedence.")

## No Artifact tool

When the session has no Artifact tool (or the owner says not to upload), do
steps 1–2, open the HTML file locally (`open` on macOS, `xdg-open` on Linux,
`start` on Windows) and say that it is a local file only. Do not delete or
change the saved link.

## Never

- Never edit the HTML by hand, or compute, round or average a figure.
- Never put notes, an address, a position, names or serial numbers on the page.
- Never create a second Artifact for the same logbook while a link is saved.

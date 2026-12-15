# ShiftIQ

ShiftIQ is a local shift and earnings tracker for people who work variable hours, earn tips, or hold multiple jobs. It turns individual shift entries into an earnings dashboard.

This is a new web-app implementation inspired by the original shift earnings tracker concept. It is not a copy of the earlier GitHub repository. The initial version was AI-assisted; review and personalize it before presenting it as your own work.

## Run on a Mac

1. Unzip the downloaded file, and open the **ShiftIQ** folder in VS Code (File > Open Folder).
2. Open Terminal > New Terminal in VS Code. Make sure you are inside the ShiftIQ folder.
3. Check that Python is installed by running `python3 --version` (Python 3.9 or later).
4. To try it with a separate database of fictional example shifts, run:

   ```sh
   python3 app.py --demo
   ```

5. Visit http://127.0.0.1:8000 in your browser.
6. To stop, return to the terminal and press Control+C.
7. To use your own records instead, run `python3 app.py` without the demo flag.

No additional packages, subscriptions, or API keys are required. If port 8000 is in use, use `python3 app.py --port 8001` and visit http://127.0.0.1:8001.

## Features

- Add, edit, and delete dated shifts for multiple jobs.
- Store shift history in SQLite between sessions.
- View earnings, hours, weighted effective hourly rate, and shift count.
- Filter the dashboard by last 7 days, last 30 days, or all time.
- Plot daily earnings (or monthly earnings for all time).
- Compare the most recent 7 days with the preceding 7 days.
- Identify the job with the highest effective hourly rate and the highest earning day within the selected period.
- Export the current filtered history to CSV.

The dashboard does not use a live AI model. The insights are deterministic calculations. AI was used in the development process, not to generate earnings predictions. Financial data stays in a local SQLite file; the app has no cloud syncing, login, tax calculations, or production-grade security. It binds only to localhost; do not expose it to the public internet.

## How the code works

| File | Purpose |
| --- | --- |
| `app.py` | Python server, database operations, validation, and calculations |
| `static/index.html` | Page structure and accessible form |
| `static/style.css` | Responsive visual design |
| `static/app.js` | Sends requests to Python and updates the page |
| `tests/test_app.py` | Tests for validation, saving, editing, deletion, metrics, and HTTP |

When you enter a shift, JavaScript sends a JSON payload to the Python server. Python validates it and writes it to SQLite. The dashboard reads selected shifts, calculates the totals, and sends the results back to JavaScript to display.

Earnings are stored as integer cents; hours are stored as hundredths of an hour. The effective hourly rate is total earnings divided by total hours, not the average of each shift's hourly rate. This prevents short shifts from receiving the same weight as long ones.

Run the tests from the project folder:

```sh
python3 -m unittest discover -s tests -v
```

## Make this your own before recording

- Open the demo and enter a fictional shift: 5 hours, $150. Explain why its hourly rate is $30.
- Edit the entry and change the earnings to $180. Its hourly rate should become $36.
- Restart the app in demo mode; check that your entry was preserved.
- Try invalid hours (for example, 0 or 25) and check the form's validation.
- Read `validate_shift`, `add_shift`, and `dashboard` in app.py. Explain in your own words what each does.
- Pick one improvement you personally care about. For a beginner-friendly contribution, add a favorite job shortcut, or adjust the insight labels/colors, then test and document that change.
- Use the accompanying demo outline as a guide, not a script to claim work you did not do.

Do not include your real work earnings, contact details, or database files in a public repository or recorded demonstration.

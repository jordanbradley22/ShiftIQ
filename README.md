# ShiftIQ

A full-stack shift and earnings tracker for hourly workers, tipped employees, and people balancing multiple jobs. ShiftIQ combines a Python backend, SQLite database, and a colorful desktop-inspired Y2K interface.

## Why I built it

As a bartender and software development student at Austin Community College, I understand how difficult it can be to track variable earnings and compare the value of different shifts. I wanted to turn that everyday problem into a practical software project while developing my full-stack programming skills.

## Dashboard preview

![ShiftIQ dashboard with fictional sample earnings](dashboard.png)

## Features

- Add, view, edit, and delete shifts across multiple jobs.
- Save shift history between sessions using SQLite.
- Calculate total earnings, hours worked, and effective hourly rates.
- Visualize earnings across the last 7 days, last 30 days, or all recorded history.
- Set a customizable 7-day earnings goal and track progress with a segmented meter.
- Remember the weekly earnings goal using browser local storage.
- Compare earnings with the previous 7-day period.
- Identify the best earning day and highest-paying job based on recorded shifts.
- Export filtered shift history as CSV.
- Enjoy a responsive interface inspired by colorful late-1990s and early-2000s desktop software.

## Technology stack

- Python: HTTP server, validation, calculations, and database operations
- SQLite: persistent local shift storage
- HTML and CSS: page structure and responsive retro interface
- JavaScript: API requests, interactive dashboard, goal tracking, and CSV export
- unittest: automated backend and API tests
- Git and GitHub: version control

## Run locally

Requirements: Python 3.9 or later. No external packages or API keys are needed.

Clone the repository:

```sh
git clone https://github.com/jordanbradley22/ShiftIQ.git
cd ShiftIQ
```

Start the application with fictional sample data:

```sh
python3 app.py --demo
```

Open http://127.0.0.1:8000 in your browser. Press Control+C in the terminal to stop the server.

To start with your own local shift records instead, run `python3 app.py`. Demo data and personal data use separate SQLite databases.

## How it works

JavaScript sends shift information to Python as JSON. The server validates the input, saves it to SQLite, calculates earnings metrics, and returns the dashboard data. JavaScript updates the interface without reloading the entire page.

Earnings are stored as integer cents and hours as integer hundredths of an hour. Effective hourly pay is calculated by dividing total earnings by total hours worked, rather than averaging individual shift rates.

The 7-day goal uses earnings from the most recent seven days regardless of the selected dashboard date range. The goal amount is stored in the browser, while the shift records are stored in SQLite.

## Testing

Run the automated test suite:

```sh
python3 -m unittest discover -s tests -v
```

The seven existing automated tests passed locally. I also manually tested creating, editing, deleting, and reloading shift data; changing the earnings goal; and confirming that the goal persists after a page refresh.

## AI-assisted development

I used ChatGPT to help develop the initial implementation, understand how the backend and frontend connect, and work through changes and debugging. I chose the weekly earnings goal and Y2K design direction, applied changes across Python, HTML, JavaScript, and CSS with AI guidance, tested the results on my Mac, and published the project through Git and VS Code.

The application's earnings insights are rule-based calculations, not live AI predictions. My goal was to use AI as a development and learning tool while verifying that the software behaves as intended.

## Current scope and future improvements

ShiftIQ is a local, single-user portfolio project, not a production financial application. It does not include authentication, cloud synchronization, or tax calculations. Shift databases are excluded from version control.

Future improvements could include calendar-week and monthly goals, more detailed earnings categories, and secure multi-device synchronization.

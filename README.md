# computer-vision-watchdog-system
Python CV Process Watchdog
A Python watchdog system that monitors a long-running computer-vision process, checks whether it is still alive, detects freezes using a heartbeat file, and automatically restarts the process when it crashes or becomes unresponsive.

Project Overview
This project demonstrates a simple fault-tolerant process supervisor. It is useful for computer-vision, robotics, automation, and real-time monitoring systems where a worker process must keep running continuously.

The repository contains:

A watchdog supervisor script
A sample CV worker process
Heartbeat-based health checking
Automatic soft reset and restart
Crash/event logging
Graceful shutdown handling
How It Works
watchdog.py starts the worker process cv_process.py.
cv_process.py writes a heartbeat timestamp to a temporary file every 0.5 seconds.
The watchdog checks the worker every 1 second.
If the worker process exits, the watchdog restarts it.
If the heartbeat is older than 3 seconds, the watchdog assumes the worker is frozen and restarts it.
Restart and shutdown events are written to log files.
Files
.
├── watchdog.py
├── cv_process.py
├── watchdog_crash_log.jsonl
└── watchdog_run.log
Requirements
Python 3.8 or later
This project uses only Python standard-library modules:

os
sys
time
subprocess
logging
signal
json
tempfile
datetime
pathlib
No external packages are required.

Running the Project
Open a terminal in the project folder and run:

python watchdog.py
The watchdog will start cv_process.py automatically.

Example output:

[WATCHDOG] INFO: Watchdog service started.
[WATCHDOG] INFO: Starting CV process...
[WATCHDOG] INFO: CV process healthy [OK]
Stop the watchdog with:

Ctrl + C
The watchdog handles shutdown gracefully and logs the stop event.

Configuration
The main settings are defined at the top of watchdog.py:

HEARTBEAT_TIMEOUT = 3.0
CHECK_INTERVAL = 1.0
MAX_RESTARTS = 5
CV_SCRIPT = "cv_process.py"
Setting	Meaning
HEARTBEAT_TIMEOUT	Maximum allowed heartbeat age before the worker is treated as frozen
CHECK_INTERVAL	How often the watchdog checks the process
MAX_RESTARTS	Maximum restart attempts before stopping
CV_SCRIPT	Worker script launched by the watchdog
Logs
The project creates two log files:

watchdog_run.log
watchdog_crash_log.jsonl
watchdog_run.log stores readable runtime logs.

watchdog_crash_log.jsonl stores structured JSONL events such as:

{"event": "CV_STARTED", "pid": 12345}
{"event": "SOFT_RESET", "reason": "Heartbeat timeout"}
{"event": "WATCHDOG_STOPPED", "restart_total": 0}
Use Cases
This project can be adapted for:

Computer-vision monitoring systems
Camera-based automation
Robotics worker processes
Edge AI applications
Long-running Python services
Process recovery experiments
Notes
cv_process.py is a placeholder worker process. In a real project, it can be replaced with an actual OpenCV, AI, camera, or sensor-processing script. The important part is that the worker should keep updating the heartbeat file while it is healthy.

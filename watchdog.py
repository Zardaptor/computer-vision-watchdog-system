import os, sys, time, subprocess, logging, signal, json
import tempfile
from datetime import datetime
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────
HEARTBEAT_FILE    = os.path.join(tempfile.gettempdir(), "cv_heartbeat")
HEARTBEAT_TIMEOUT = 3.0
CHECK_INTERVAL    = 1.0
MAX_RESTARTS      = 5
LOG_FILE          = "watchdog_crash_log.jsonl"  
CV_SCRIPT         = "cv_process.py"
# ───────────────────────────────────────────────────────────────

sys.stdout.reconfigure(encoding="utf-8")  # ← FIXED: moved OUT of basicConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [WATCHDOG] %(levelname)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("watchdog_run.log", encoding="utf-8")
    ]  # ← FIXED: removed sys.stdout.reconfigure from inside handlers list
)
log = logging.getLogger("watchdog")


class CrashLogger:
    """Logs every event to a JSONL file for post-race analysis."""

    def __init__(self, path: str):
        self.path = path

    def write(self, event: str, details: dict):
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "event":     event,
            **details
        }
        with open(self.path, "a") as f:
            f.write(json.dumps(record) + "\n")
        log.info(f"Logged event: {event} | {details}")


class SystemWatchdog:
    def __init__(self):
        self.cv_process     = None
        self.restart_count  = 0
        self.total_restarts = 0
        self.logger         = CrashLogger(LOG_FILE)
        self.running        = True

        signal.signal(signal.SIGINT,  self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

    # ── Heartbeat Check ─────────────────────────────────────────
    def _is_heartbeat_alive(self) -> bool:
        try:
            mtime = Path(HEARTBEAT_FILE).stat().st_mtime
            age   = time.time() - mtime
            if age > HEARTBEAT_TIMEOUT:
                log.warning(f"Heartbeat stale! Age={age:.1f}s (limit={HEARTBEAT_TIMEOUT}s)")
                return False
            return True
        except FileNotFoundError:
            log.warning("Heartbeat file missing.")
            return False

    # ── Process Health ───────────────────────────────────────────
    def _is_process_alive(self) -> bool:
        return (
            self.cv_process is not None and
            self.cv_process.poll() is None
        )

    # ── Soft Reset ───────────────────────────────────────────────
    def _soft_reset(self, reason: str):
        log.error(f"SOFT RESET triggered. Reason: {reason}")

        self.logger.write("SOFT_RESET", {
            "reason":        reason,
            "restart_count": self.restart_count,
            "pid_killed":    self.cv_process.pid if self.cv_process else None
        })

        # 1. Kill existing process
        if self.cv_process and self.cv_process.poll() is None:
            self.cv_process.terminate()
            try:
                self.cv_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.cv_process.kill()
                log.warning("Force-killed unresponsive CV process.")

        # 2. Clear stale heartbeat
        Path(HEARTBEAT_FILE).unlink(missing_ok=True)

        # 3. Restart
        self.restart_count  += 1
        self.total_restarts += 1

        if self.restart_count > MAX_RESTARTS:
            log.critical("MAX RESTARTS exceeded. Manual intervention required!")
            self.logger.write("FATAL", {"message": "Exceeded max restart limit"})
            self.running = False
            return

        time.sleep(1)
        self._start_cv_process()

    # ── Start CV Process ─────────────────────────────────────────
    def _start_cv_process(self):  # ← FIXED: correct indentation
        log.info(f"Starting CV process (attempt #{self.restart_count + 1})...")
        self.cv_process = subprocess.Popen(
            [sys.executable, CV_SCRIPT],
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
        self.logger.write("CV_STARTED", {"pid": self.cv_process.pid})
        log.info(f"CV process started. PID={self.cv_process.pid}")

    # ── Main Loop ────────────────────────────────────────────────
    def run(self):
        log.info("Watchdog service started.")
        log.info(f"Heartbeat file: {HEARTBEAT_FILE}")
        self._start_cv_process()

        while self.running:
            time.sleep(CHECK_INTERVAL)

            if not self._is_process_alive():
                exit_code = self.cv_process.returncode
                self._soft_reset(reason=f"Process died (exit code {exit_code})")

            elif not self._is_heartbeat_alive():
                self._soft_reset(reason="Heartbeat timeout — process hung/frozen")

            else:
                self.restart_count = 0
                log.info("CV process healthy [OK]")

    # ── Shutdown ─────────────────────────────────────────────────
    def _shutdown(self, *_):
        log.info("Watchdog shutting down gracefully...")
        self.running = False
        if self.cv_process:
            self.cv_process.terminate()
        self.logger.write("WATCHDOG_STOPPED", {
            "restart_total": self.total_restarts
        })
        log.info("Watchdog terminated")
        sys.exit(0)


if __name__ == "__main__":
    SystemWatchdog().run()
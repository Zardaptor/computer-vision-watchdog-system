import time, os, tempfile

HEARTBEAT_FILE = os.path.join(tempfile.gettempdir(), "cv_heartbeat")


def cv_worker():
    print(f"[CV] Started. PID={os.getpid()} | Heartbeat → {HEARTBEAT_FILE}", flush=True)
    iteration = 0

    while True:
        time.sleep(0.5)
        iteration += 1

        try:
            with open(HEARTBEAT_FILE, "w") as f:
                f.write(str(time.time()))
            print(f"[CV] Heartbeat #{iteration} sent.", flush=True)

        except OSError as e:
            print(f"[CV] Heartbeat write failed: {e}", flush=True)


if __name__ == "__main__":
    cv_worker()
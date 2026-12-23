import logging
import random
import time

log = logging.getLogger("app.retry")

def retry(fn, is_transient, attempts=4, base=2.0):
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:
            if i == attempts - 1 or not is_transient(e):
                raise
            delay = base * 2 ** i + random.random()
            log.warning("ניסיון %s נכשל (%s), ממתין %.1f שניות", i + 1, type(e).__name__, delay)
            time.sleep(delay)

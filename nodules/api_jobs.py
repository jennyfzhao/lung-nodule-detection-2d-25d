"""Bounded single-worker inference queue for a small research demonstration."""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from time import monotonic
from uuid import uuid4


class Busy(Exception):
    pass


class Jobs:
    def __init__(self, runner, ttl=900, cooldown=10):
        self.runner, self.ttl, self.cooldown = runner, ttl, cooldown
        self.lock = Lock()
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.items = {}
        self.last_start = float("-inf")

    def _expire(self, now):
        for job, item in list(self.items.items()):
            if item["status"] != "running" and now - item["updated"] >= self.ttl:
                del self.items[job]

    def submit(self, case, model):
        now = monotonic()
        with self.lock:
            self._expire(now)
            for job, item in self.items.items():
                if item["key"] == (case, model) and item["status"] in ("running", "complete"):
                    return job, True
            if any(i["status"] == "running" for i in self.items.values()) or now-self.last_start < self.cooldown:
                raise Busy()
            if len(self.items) >= 8:
                oldest = min(self.items, key=lambda j: self.items[j]["updated"])
                del self.items[oldest]
            job = uuid4().hex
            self.items[job] = {"key": (case, model), "status": "running", "updated": now}
            self.last_start = now
            self.executor.submit(self._execute, job, case, model)
            return job, False

    def _execute(self, job, case, model):
        try:
            result = self.runner(case, model)
            update = {"status": "complete", "result": result}
        except Exception:
            update = {"status": "failed", "message": "Inference failed. Contact the research demo operator."}
        with self.lock:
            self.items[job].update(update, updated=monotonic())

    def get(self, job):
        with self.lock:
            self._expire(monotonic())
            item = self.items.get(job)
            return {k: v for k, v in item.items() if k not in ("key", "updated")} if item else None

    def close(self):
        self.executor.shutdown(wait=True)

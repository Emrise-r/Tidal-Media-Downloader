#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  workers.py
@Desc    :  Work outside the window's thread, so the window never freezes, and what comes back from it.
"""
import requests
from PyQt5.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal


class Job(QRunnable):
    """Runs a function in a thread pool and reports back in the window's thread."""

    class Signals(QObject):
        done = pyqtSignal(object)
        failed = pyqtSignal(object)

    def __init__(self, work):
        super().__init__()
        self.work = work
        self.signals = Job.Signals()
        self.setAutoDelete(False)

    def run(self):
        try:
            result = self.work()
        except Exception as e:
            self.signals.failed.emit(e)
        else:
            self.signals.done.emit(result)


class Workers(QThreadPool):
    """Runs functions in a number of threads. The answers arrive in the window's thread."""

    def __init__(self, parent, threads):
        super().__init__(parent)
        self.setMaxThreadCount(threads)
        self.jobs = set()

    def do(self, work, done, failed=None):
        job = Job(work)
        self.jobs.add(job)

        def finish(callback):
            def slot(value):
                self.jobs.discard(job)
                if callback:
                    callback(value)
            return slot
        job.signals.done.connect(finish(done))
        job.signals.failed.connect(finish(failed))
        self.start(job)


class Stream(QObject):
    """Stands in for stdout: print() from any thread arrives as a signal."""
    text = pyqtSignal(str)
    encoding = 'utf-8'

    def write(self, text):
        self.text.emit(str(text))
        return len(str(text))

    def flush(self):
        pass

    def isatty(self):
        return False


def explain(error):
    """One plain sentence for a failed request. The API hides network errors behind its own text."""
    text = str(error).replace('Get operation err!', '').strip()
    if isinstance(error, requests.RequestException) or not text:
        return 'Can’t reach TIDAL. Check your internet connection and try again.'
    return text

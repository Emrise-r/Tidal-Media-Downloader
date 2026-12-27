#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  pkce_android.py
@Desc    :  Android (Termux) support for the PKCE login.

            Termux can't own the tidal:// scheme, so a small companion app
            (TIDALDL-ANDROID/) receives the redirect and forwards the code to
            the loopback server in pkce.py.
"""
import shutil
import subprocess

HELPER_PACKAGE = 'io.github.emrise_r.tidaldl.login'
# Always the newest helper: the repo's GitHub Releases are used for this app only
# (the Python package is released on PyPI).
HELPER_URL = ('https://github.com/Emrise-r/Tidal-Media-Downloader'
              '/releases/latest/download/tidal-dl-login-helper.apk')


def helper_missing():
    """
    True only when Android clearly says the app isn't installed. If the check itself
    fails, return False: never nag someone who may already have it.
    """
    pm = shutil.which('pm')
    if not pm:
        return False
    try:
        # Android blocks `pm` from using the terminal directly, so give it pipes only.
        res = subprocess.run([pm, 'path', HELPER_PACKAGE], stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False
    return res.returncode == 1 and not res.stdout.strip()

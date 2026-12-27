#!/usr/bin/env python3
"""
One-time setup for release signing. Creates the signing key in signing/ (ignored by git) and
stores it in the repository's GitHub Secrets for .github/workflows/login-helper.yml.

    python setup_signing.py

Safe to run again: an existing key is kept and only uploaded again. Needs JAVA_HOME and the
GitHub CLI (`gh auth login`). The password is never printed; it is saved in signing/key-info.txt.
"""
import base64
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

REPO = 'Emrise-r/Tidal-Media-Downloader'
ALIAS = 'helper'
SIGNING = Path(__file__).resolve().parent / 'signing'
KEYSTORE = SIGNING / 'tidal-dl-helper.jks'
INFO = SIGNING / 'key-info.txt'


def find_gh():
    gh = shutil.which('gh') or r'C:\Program Files\GitHub CLI\gh.exe'
    if not Path(gh).exists():
        sys.exit('GitHub CLI (gh) not found.')
    if subprocess.run([gh, 'auth', 'status'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        sys.exit('Not logged in to GitHub. Run: gh auth login')
    return gh


def create_key(keytool):
    password = secrets.token_urlsafe(24)
    SIGNING.mkdir(exist_ok=True)
    # Save the password first: a key without its password is useless.
    INFO.write_text('Signing key for the tidal-dl login helper (Android).\n'
                    'Keep this folder private and backed up: app updates need this exact key.\n\n'
                    'file: %s\nalias: %s\npassword: %s\n' % (KEYSTORE.name, ALIAS, password), encoding='utf-8')
    subprocess.run([keytool, '-genkeypair', '-keystore', str(KEYSTORE), '-storetype', 'PKCS12',
                    '-storepass:env', 'HELPER_PASSWORD', '-alias', ALIAS, '-keyalg', 'RSA',
                    '-keysize', '4096', '-validity', '10000', '-dname', 'CN=emrise'],
                   env=dict(os.environ, HELPER_PASSWORD=password), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    keytool = Path(os.environ.get('JAVA_HOME', '')) / 'bin' / ('keytool.exe' if os.name == 'nt' else 'keytool')
    if not os.environ.get('JAVA_HOME') or not keytool.exists():
        sys.exit('Set JAVA_HOME to your JDK folder.')
    gh = find_gh()
    if subprocess.run(['git', 'check-ignore', '-q', str(KEYSTORE)], cwd=SIGNING.parent).returncode \
            or subprocess.run(['git', 'check-ignore', '-q', str(INFO)], cwd=SIGNING.parent).returncode:
        sys.exit('Stopped: signing/ is not ignored by git.')

    if KEYSTORE.exists() and INFO.exists():
        print('Using the existing key.')
    elif KEYSTORE.exists():
        sys.exit('Stopped: %s exists but %s is missing.' % (KEYSTORE, INFO.name))
    else:
        create_key(str(keytool))
        print('Created the key.')

    password = INFO.read_text(encoding='utf-8').split('password: ', 1)[1].strip()
    for name, value in (('HELPER_KEYSTORE_BASE64', base64.b64encode(KEYSTORE.read_bytes())),
                        ('HELPER_KEYSTORE_PASSWORD', password.encode()),
                        ('HELPER_KEY_ALIAS', ALIAS.encode())):
        subprocess.run([gh, 'secret', 'set', name, '-R', REPO], input=value, check=True)
    print('\nDone. Back up this folder somewhere safe:\n  %s' % SIGNING)


if __name__ == '__main__':
    main()

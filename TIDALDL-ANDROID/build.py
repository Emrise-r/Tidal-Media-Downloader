#!/usr/bin/env python3
"""
Build the tidal-dl login helper APK. No Gradle and no dependencies: only a JDK (17+) and
an Android SDK with platforms;android-36 and build-tools;36.0.0.

    python build.py              debug-signed APK, for your own phone
    python build.py --release    signed with your key, taken from the environment:
                                 HELPER_KEYSTORE, HELPER_KEYSTORE_PASSWORD, HELPER_KEY_ALIAS

The SDK and JDK come from ANDROID_HOME and JAVA_HOME.
"""
import argparse
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'build'
API = '36'
MIN_API = '24'
BUILD_TOOLS = '36.0.0'
EXE = '.exe' if os.name == 'nt' else ''


def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def env_dir(name):
    value = os.environ.get(name)
    if not value or not Path(value).is_dir():
        sys.exit('Set %s to an existing folder.' % name)
    return Path(value)


def signing_args(release, keytool):
    if release:
        for name in ('HELPER_KEYSTORE', 'HELPER_KEYSTORE_PASSWORD', 'HELPER_KEY_ALIAS'):
            if not os.environ.get(name):
                sys.exit('--release needs %s.' % name)
        return ['--ks', os.environ['HELPER_KEYSTORE'],
                '--ks-pass', 'env:HELPER_KEYSTORE_PASSWORD',
                '--ks-key-alias', os.environ['HELPER_KEY_ALIAS']]
    # Android's standard, publicly known debug key; reused so updates install cleanly.
    store = Path.home() / '.android' / 'debug.keystore'
    if not store.exists():
        store.parent.mkdir(exist_ok=True)
        run(keytool, '-genkeypair', '-keystore', store, '-storepass', 'android',
            '-keypass', 'android', '-alias', 'androiddebugkey', '-keyalg', 'RSA',
            '-keysize', '2048', '-validity', '10000', '-dname', 'CN=Android Debug,O=Android,C=US')
    return ['--ks', store, '--ks-pass', 'pass:android', '--ks-key-alias', 'androiddebugkey']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--release', action='store_true')
    args = parser.parse_args()

    sdk, jdk = env_dir('ANDROID_HOME'), env_dir('JAVA_HOME')
    tools = sdk / 'build-tools' / BUILD_TOOLS
    android_jar = sdk / 'platforms' / ('android-' + API) / 'android.jar'
    for needed in (tools, android_jar):
        if not needed.exists():
            sys.exit('Missing %s' % needed)
    java, javac, keytool = (jdk / 'bin' / (n + EXE) for n in ('java', 'javac', 'keytool'))

    shutil.rmtree(OUT, ignore_errors=True)
    for name in ('gen', 'classes', 'dex'):
        (OUT / name).mkdir(parents=True)

    run(tools / ('aapt2' + EXE), 'compile', '--dir', HERE / 'res', '-o', OUT / 'res.zip')
    run(tools / ('aapt2' + EXE), 'link', '-I', android_jar, '--manifest', HERE / 'AndroidManifest.xml',
        '--min-sdk-version', MIN_API, '--target-sdk-version', API,
        '--java', OUT / 'gen', '-o', OUT / 'raw.apk', OUT / 'res.zip')

    sources = sorted((HERE / 'src').rglob('*.java')) + sorted((OUT / 'gen').rglob('*.java'))
    run(javac, '-Xlint:all,-options', '-Werror', '-source', '8', '-target', '8',
        '-bootclasspath', android_jar, '-encoding', 'UTF-8', '-d', OUT / 'classes', *sources)
    run(java, '-cp', tools / 'lib' / 'd8.jar', 'com.android.tools.r8.D8', '--release',
        '--lib', android_jar, '--min-api', MIN_API, '--output', OUT / 'dex',
        *sorted((OUT / 'classes').rglob('*.class')))
    with zipfile.ZipFile(OUT / 'raw.apk', 'a', zipfile.ZIP_DEFLATED) as apk:
        apk.write(OUT / 'dex' / 'classes.dex', 'classes.dex')

    final = OUT / ('tidal-dl-login-helper%s.apk' % ('' if args.release else '-debug'))
    run(tools / ('zipalign' + EXE), '-f', '4', OUT / 'raw.apk', final)
    signer = [java, '-jar', tools / 'lib' / 'apksigner.jar']
    run(*signer, 'sign', *signing_args(args.release, keytool), final)
    run(*signer, 'verify', '--min-sdk-version', MIN_API, final)
    print('Built %s (%d KB)' % (final, final.stat().st_size // 1024))


if __name__ == '__main__':
    main()

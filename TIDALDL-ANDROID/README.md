# tidal-dl login helper

Android app that receives TIDAL's login redirect (`tidal://login/auth`) and passes it to
`tidal-dl` running in Termux, over `127.0.0.1:8989`. One Java file, no libraries, no Gradle.

## Build

Needs a JDK (17+) and an Android SDK with `platforms;android-36` and `build-tools;36.0.0`.
Set `JAVA_HOME` and `ANDROID_HOME`, then:

```shell
python build.py              # debug-signed, for your own phone
adb install -r build/tidal-dl-login-helper-debug.apk
```

## Release

1. Raise `versionCode` and `versionName` in `AndroidManifest.xml`.
2. Push a tag that matches: `login-helper-v<versionName>`.

`.github/workflows/login-helper.yml` then builds, signs, and publishes the APK.

### Signing key (once)

`python setup_signing.py` creates the key in `signing/` and stores it in GitHub Secrets. Git ignores
that folder, so back it up yourself: Android only accepts updates signed with the same key. To
restore it on another computer, copy the folder back.

# 📱 Grocery AI — Android (Capacitor)

This folder turns the existing web app into a real Android `.apk` / `.aab` you
can install on a phone or publish to the **Google Play Store**. It uses
[Capacitor](https://capacitorjs.com) to wrap the Next.js frontend in a native
shell.

```
mobile/
├── public/
│   └── index.html          # offline fallback splash
├── resources/              # (place icon.png + splash.png here)
├── capacitor.config.ts     # change REMOTE_URL + appId
├── package.json
└── README.md
```

There are two ways to ship:

| Mode      | What it does                                         | When to use          |
| --------- | ---------------------------------------------------- | -------------------- |
| **Remote** *(default)* | App loads `https://grocery.yourdomain.com` inside the WebView. APK stays tiny. Web updates are instant — no Play resubmit. | Most users — start here. |
| **Bundled** | Copy `frontend/out/*` into `mobile/public/` and remove `server.url`. App ships fully offline. | Slow connections / kiosk use. |

---

## 0) Prerequisites (one-time)

| Tool             | Why                              | Install |
| ---------------- | -------------------------------- | ------- |
| Node 18+         | Capacitor CLI                    | nodejs.org |
| JDK 17           | Android Gradle build             | Adoptium / `winget install EclipseAdoptium.Temurin.17.JDK` |
| Android Studio   | Android SDK + emulator + signing | developer.android.com/studio |
| Android device   | (or emulator) for testing        | Enable **Developer Options → USB debugging** |

In Android Studio open **SDK Manager** and install:
- **Android SDK Platform 34**
- **Android SDK Build-Tools 34.0.0**
- **Android SDK Command-line Tools (latest)**
- **Android Emulator** (optional)

Set env vars (Windows PowerShell, run once):

```powershell
setx ANDROID_HOME "$env:LOCALAPPDATA\Android\Sdk"
setx JAVA_HOME "C:\Program Files\Eclipse Adoptium\jdk-17.0.x-hotspot"
```

Restart your terminal afterwards.

---

## 1) Configure the app

Edit `capacitor.config.ts`:

```ts
const REMOTE_URL = "https://grocery.YOURDOMAIN.com";   // your Hostinger subdomain
appId:   "com.YOURBRAND.groceryai",                    // unique reverse-DNS
appName: "Grocery AI",
```

If you want **Bundled mode** instead: comment out the whole `server: {}` block.

---

## 2) Install dependencies + add the Android platform

```bash
cd G:/Ai-assitent/grocery-ai-planner/mobile
npm install
npx cap add android
```

This generates the `android/` folder (a real Android Studio project — don't
edit it by hand unless needed; it gets re-synced by Capacitor).

---

## 3) (Bundled mode only) Pull in the web build

Skip if you're using Remote mode.

```bash
cd ../frontend
npm run build                     # produces frontend/out
cd ../mobile
# replace public/ with the static export
rm -rf public && cp -r ../frontend/out public
npx cap sync android
```

---

## 4) Run on a device or emulator

Plug in a phone with USB debugging on, **or** start an emulator from Android
Studio's **Device Manager**, then:

```bash
npx cap run android
```

Capacitor builds, installs, and launches the app. Logs stream to your terminal.

To open the project in Android Studio for debugging:

```bash
npx cap open android
```

---

## 5) Build a signed release

### 5a) Generate a signing key (one-time)

```bash
keytool -genkey -v -keystore release.keystore ^
  -alias grocery-ai -keyalg RSA -keysize 2048 -validity 10000
```

Save `release.keystore` somewhere safe (NOT in git — `.gitignore` already
excludes `*.keystore`). Remember the passwords.

### 5b) Tell Gradle about the key

Create `mobile/android/keystore.properties`:

```
storeFile=../../release.keystore
storePassword=YOUR_STORE_PASSWORD
keyAlias=grocery-ai
keyPassword=YOUR_KEY_PASSWORD
```

In `mobile/android/app/build.gradle`, inside the `android { ... }` block, add:

```gradle
def kp = new Properties()
file(rootProject.file("keystore.properties")).withInputStream { kp.load(it) }

signingConfigs {
    release {
        storeFile     file(kp["storeFile"])
        storePassword kp["storePassword"]
        keyAlias      kp["keyAlias"]
        keyPassword   kp["keyPassword"]
    }
}

buildTypes {
    release {
        signingConfig signingConfigs.release
        minifyEnabled false
    }
}
```

### 5c) Build the artefact

```bash
cd mobile/android
# APK for sideloading / sharing
./gradlew assembleRelease
# AAB for Play Store
./gradlew bundleRelease
```

Output:
- `android/app/build/outputs/apk/release/app-release.apk`
- `android/app/build/outputs/bundle/release/app-release.aab`

---

## 6) Install on your own phone

```bash
adb install android/app/build/outputs/apk/release/app-release.apk
```

Or copy the `.apk` to the phone via USB / Google Drive and tap to install
(allow "Install from unknown sources" the first time).

---

## 7) Publish to Google Play Store

1. Sign up at **play.google.com/console** (one-time $25 fee).
2. **Create app** → fill in name, default language, type: App, paid: Free.
3. Under **App content**, fill privacy policy URL, content rating, target
   audience.
4. **Production → Create new release** → upload `app-release.aab`.
5. Add **screenshots** (phone + 7-inch tablet), **feature graphic**
   (1024×500), **app icon** (512×512).
6. Add the **store listing** copy: short + full description.
7. **Review release → Roll out to Production**. First review takes 1-7 days.

---

## 8) Customising icon + splash screen

Place `resources/icon.png` (1024×1024) and `resources/splash.png` (2732×2732)
in this folder, then:

```bash
npm install -g @capacitor/assets
npx capacitor-assets generate --android
```

This writes correctly-sized launcher icons + splash images into
`android/app/src/main/res/`.

---

## 9) Native file picker (optional upgrade)

The web `<input type="file">` already works inside Capacitor's WebView, so the
existing `/upload` page works as-is. For a nicer Android-native picker (or to
read CSVs from Google Drive), install the Capacitor Filesystem plugin:

```bash
npm install @capacitor/filesystem
npx cap sync android
```

Then read files via `Filesystem.readFile()` in a small wrapper around
`api.upload()`. Optional — skip until you need it.

---

## 10) When the web app changes

| Change            | Steps |
| ----------------- | ----- |
| Web content (any) | Rebuild + redeploy `frontend/out` to Hostinger. **APK does not need to change** in Remote mode. |
| Native deps / app icon / splash / `appId` / version | Bump `versionCode` + `versionName` in `android/app/build.gradle`, `npm run sync`, rebuild AAB, upload new release to Play Console. |

---

## 🔐 CORS reminder

Your Render backend already accepts `https://grocery.yourdomain.com` via the
`FRONTEND_ORIGIN` env var. Capacitor's WebView in Remote mode loads from that
exact origin, so requests just work. **Bundled mode** is different — its origin
is `https://localhost`, so add this on Render:

```
FRONTEND_ORIGIN=https://grocery.yourdomain.com,https://localhost,capacitor://localhost
```

…and redeploy the backend.

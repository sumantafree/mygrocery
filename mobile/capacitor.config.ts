import type { CapacitorConfig } from "@capacitor/cli";

/**
 * Two deployment modes:
 *
 *  A) REMOTE (recommended) — server.url points at your live Hostinger subdomain.
 *     The APK is tiny and content updates without re-publishing to Play Store.
 *     Comment out `server` to disable.
 *
 *  B) BUNDLED — copy `frontend/out` into ./public, then `npm run sync`.
 *     The whole web app ships inside the APK and works offline.
 */
const REMOTE_URL = "https://grocery.yourdomain.com"; // ← change to your subdomain

const config: CapacitorConfig = {
  appId: "com.theaihublab.groceryai",     // ← reverse-DNS, must be unique on Play
  appName: "Grocery AI",
  webDir: "public",                        // fallback shell for bundled mode

  server: {
    url: REMOTE_URL,
    cleartext: false,
    androidScheme: "https",
  },

  android: {
    allowMixedContent: false,
    backgroundColor: "#10b981",
  },

  plugins: {
    SplashScreen: {
      launchShowDuration: 1200,
      backgroundColor: "#10b981",
      androidSplashResourceName: "splash",
      showSpinner: false,
    },
    StatusBar: {
      style: "DARK",
      backgroundColor: "#047857",
    },
  },
};

export default config;

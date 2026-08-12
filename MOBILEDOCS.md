# Mobile (Capacitor) wrapper

This is a minimal WebView wrapper that loads the hosted app URL.

Steps:

1. Copy web assets or point `START_URL` to your hosted Render URL.
2. Install Capacitor and create the Android project:

```bash
cd mobile
npm install
npx @capacitor/cli create app com.nova.chatbot Nova --webDir=www
npx cap add android
npx cap open android
```

3. Build Android APK from Android Studio.

Note: building APK requires Android SDK and JDK on your machine.

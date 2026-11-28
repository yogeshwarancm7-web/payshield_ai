# PayShield AI — WhatsApp Share-Target PWA

This is a standalone version of PayShield that installs on Android and appears
as an option in WhatsApp's native **Share** menu for images. Share a suspicious
QR straight from a WhatsApp chat → PayShield opens → auto-scans → shows the
verdict.

## Why this is separate from your Streamlit app

Android's Share sheet only works with installed, real, HTTPS-hosted Progressive
Web Apps that declare a `share_target` in their manifest. Streamlit doesn't let
you control the manifest or register a service worker, so this had to be built
as a small standalone site (`index.html` + `manifest.json` + `sw.js` +
`engine.js`) that reimplements your `engine.py` scoring logic in JavaScript.
The scoring, thresholds (25 / 60 / 90), and indicator messages are the same as
your Python engine.

**Known gaps vs. the Python engine** (see comments at the top of `engine.js`):
- Multi-hop redirect tracing needs a server (browsers block reading
  cross-origin redirect chains). This version reports the URL as given,
  single-hop. A serverless function can restore this — ask me if you want it.
- Physical sticker-tamper detection (OpenCV contour analysis) isn't included —
  would need OpenCV.js, which is a heavy dependency for an MVP.
- "Block sender" cannot be automated by any app — WhatsApp doesn't expose that
  to third parties. The app shows the 2-tap manual steps instead.

## Deploy it (free, ~2 minutes, gives you HTTPS automatically)

**Option A — Netlify (easiest)**
1. Go to https://app.netlify.com/drop
2. Drag the entire `webapp` folder onto the page.
3. Netlify gives you a live URL like `https://your-app-name.netlify.app`.
4. Done — that URL is your installable app.

**Option B — GitHub Pages**
1. Create a new GitHub repo, push the contents of this `webapp` folder to it.
2. Repo Settings → Pages → set source to the `main` branch, root folder.
3. GitHub gives you a URL like `https://yourusername.github.io/reponame/`.

Either way, keep all files (`index.html`, `manifest.json`, `sw.js`,
`engine.js`, `icons/`) at the same folder level — the paths in the code assume
that.

## Install it on your Android phone

1. Open the deployed URL in **Chrome** on your phone.
2. Tap the install banner (or Chrome menu → **Add to Home Screen** / **Install app**).
3. This registers it as a real app with Android, including as a Share target.

## Test the WhatsApp flow

1. Send yourself a QR code image on WhatsApp (or use one of your demo scenarios rendered as an image).
2. Open the image in WhatsApp, tap **Share**.
3. **PayShield AI** should now appear in the share sheet alongside Gmail, Instagram, etc.
4. Tap it — the app opens, auto-decodes the QR, and shows the risk verdict immediately.

If PayShield doesn't show up in the share sheet: make sure you installed it
(step above) rather than just visiting the site — a share target only
registers after installation, and only over HTTPS.

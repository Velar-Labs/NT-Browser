# Material You New Tab

A Chrome extension (Manifest V3) that replaces the new tab page with a Material You (Material 3) home screen.

## Install

1. Unzip `material-you-newtab.zip`.
2. Open `chrome://extensions` and turn on **Developer mode** (top right).
3. Click **Load unpacked** and choose the `material-you-newtab` folder.
4. Open a new tab. If Chrome asks whether to keep the new tab page change, choose **Keep it**.

Chrome asks for permission to use your location only if you pick "Use my location" for the weather.

## Features

- **Dynamic color:** pick a seed color, one of eight presets, or upload a wallpaper and the palette is extracted from it. Six palette styles (Tonal spot, Vibrant, Expressive, Fidelity, Neutral, Monochrome) and light, dark or system mode.
- **Clock:** four styles (Stacked, Inline, Pill, Analog), 12/24-hour, optional seconds and date.
- **Weather:** current conditions, feels-like, humidity, wind and a 5-day forecast. Use your location or search for a city. °C or °F.
- **Search bar (M3 search bar with a docked suggestion view):**
  - **Web search** with Google, Bing or DuckDuckGo, live suggestions and direct URL entry.
  - **AI Mode:** the spark button switches the bar to asking an AI. Choose Google AI Mode (default), ChatGPT, Perplexity or Claude in Settings → Search. Every suggestion list also ends with an "Ask AI Mode" row, and `Shift+Enter` sends a query to the other mode.
  - **Image search:** click the camera to upload an image, drag one onto the bar, paste one into it, or paste an image link. Images are searched with Google Lens (large photos are resized and stripped of location data before upload).
  - **Voice search:** a full-screen listening view with a shape-morphing microphone. It works in either mode, and explains what to do if the microphone is blocked or missing.
- **Shortcuts in Material 3 Expressive shapes:** up to 12 tiles drawn in shapes from the M3 shape library (cookies, clovers, sunny, soft burst, flower, arch, pill, gem, pentagon, heart and more). Choose "Mixed" so every tile gets a different shape, or one shape for all, in Settings → Shortcuts; give any single shortcut its own shape from its ⋮ menu. Tiles morph and turn on hover, use tonal or neutral colors, and can hide their names. Drag tiles to reorder.
- **To-do list** and **focus timer** (Pomodoro) with the M3 Expressive wavy progress ring. The timer sends a notification when a session ends, even if no new tab is open, and stays in sync across tabs.
- **Backgrounds:** gradient, solid, or your own wallpaper with dim and blur controls.
- **Backup:** export and import settings as a JSON file, or reset everything (with undo).

Keyboard: `/` focuses search, `Shift+Enter` sends the query to the other mode (search or AI), `,` opens settings, `Esc` closes settings, suggestions, the image panel or voice search, `↑` `↓` move through suggestions.

## Matching Chrome's colors

Chrome doesn't let a new tab extension recolor the browser window itself. Instead, **Settings → Chrome** builds a regular Chrome theme from your current palette (light or dark) and downloads it as a zip:

1. Unzip the downloaded theme.
2. On `chrome://extensions` (Developer mode on), click **Load unpacked** and select the unzipped theme folder.

Loading a new theme replaces the previous one. To go back to the default look, use **Reset to default** in `chrome://settings/appearance`.

## Data sources and privacy

- Weather: [Open-Meteo](https://open-meteo.com) forecast and geocoding APIs (no account or key).
- Place name for "Use my location": BigDataCloud's free client-side reverse geocoding.
- Search suggestions: Google's suggestion endpoint, only while you type and only if suggestions are on.
- Image search: images you choose are uploaded to Google Lens only when you start an image search.
- Voice search: Chrome's built-in speech recognition, which sends audio to Google while the listening view is open.
- Site icons come from Chrome's built-in favicon cache.

Settings, tasks and your wallpaper are stored locally in `chrome.storage.local`. Nothing is sent anywhere else.

## Project layout

```
manifest.json      MV3 manifest (new tab override, service worker)
newtab.html        Page shell
background.js      Opens a tab on install/toolbar click; timer alarms and notifications
css/styles.css     All styles (Material 3 tokens, components, layout)
js/color.js        Color engine: tonal palettes, schemes, wallpaper color extraction
js/shapes.js       M3 Expressive shape library; all shapes share one path structure so they can morph
js/main.js         Entry point; wires up the widgets
js/*.js            Store, theme, clock, search, shortcuts, weather, to-do, timer, settings, Chrome theme builder
icons/             Extension icons
```

The color engine is an OKLCH-based implementation of Material's tonal-palette approach (exact CIE L* tones), not Google's HCT library, so colors are close to but not identical to Android's.

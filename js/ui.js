/* ui.js — the shared presentation layer: primitives, the modal/sheet stack, toasts and mutations.
 *
 * LAYER 2 (see docs/APP-JS-SPLIT-PLAN.md). Imports util + store; every screen imports THIS.
 *
 * The modal stack is the one piece with real state. openModal REPLACES the current top (so every
 * single-modal flow behaves as it always did — the stack is just length 1), pushModal stacks a CHILD over
 * its parent, closeModal pops back. `_stack` is a synchronous mirror of the rendered state so an opener
 * can ask "is a modal already up?" without waiting for a render. App owns the actual rendering, and
 * registers its setter through setModalRenderer — an imported binding is read-only, so the previous
 * direct assignment to _setStack cannot cross a module boundary.
 *
 * _sheetStack is separate and deliberately so: it tracks MOUNTED Sheet tokens, and only the topmost one
 * handles Esc/Enter/Tab. Without it a child sheet's Escape would close its parent too.
 */

import { $, esc, tkey, ipOf, isPrivIp, HOST_AUTO, fmtBytes, rateIn, niceScaleCeilIn, seen, panelNowS, isMobile, workWord } from "./util.js";
import { Store, api, bus, useStore } from "./store.js";
import { go } from "./router.js";
import { lang, setLang, LANGS, nextLang, T, Tsplit, Trich, srvText, srvVars } from "./i18n.js";
import { IFACE_COLOR_DEFAULTS, THEME_COLOR_DEFAULT, THEME_COLOR_LIGHT_DEFAULT, THEME_MODES,
         clampBrand, hexLum, pickThemed, resolvedTheme, themeMode } from "./theme.js";
import { targetType, peerUncategorised, awgGen, awgGenPending, nodeStale, tip3 } from "./model.js";
import { turnColor, turnFork, turnForkList, forkLabel, CSQTT_DEFAULT_LINE } from "./turn-catalog.js";
import { h, render, Fragment } from "preact";
import { useState, useEffect, useLayoutEffect, useRef } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

// ───────────────────────── icons + panels ─────────────────────────
export const ICON = {
  arrow: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 18l6-6-6-6"/></svg>',
  dots: '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><circle cx="5" cy="12" r="2.1"/><circle cx="12" cy="12" r="2.1"/><circle cx="19" cy="12" r="2.1"/></svg>',
  waves: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M3 8q3.5-4 7 0t7 0"/><path d="M3 13q3.5-4 7 0t7 0"/><path d="M3 18q3.5-4 7 0t7 0"/></svg>',
  off: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/></svg>',
  back: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 18l-6-6 6-6"/></svg>',
  search: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>',
  copy: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>',
  pencil: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>',
  check: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M20 6 9 17l-5-5"/></svg>',
  warn: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/></svg>',
  info: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>',
  x: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>',
  refresh: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 2v6h-6M3 12a9 9 0 0 1 15-6.7L21 8M3 22v-6h6M21 12a9 9 0 0 1-15 6.7L3 16"/></svg>',
  err: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="m15 9-6 6M9 9l6 6"/></svg>',
  download: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3v12m0 0 4-4m-4 4-4-4M5 21h14"/></svg>',
  play: '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M7 4l13 8-13 8z"/></svg>',
  stop: '<svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" stroke="none"><rect x="5" y="5" width="14" height="14" rx="2"/></svg>',
  plus: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14M5 12h14"/></svg>',
  server: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><rect x="3" y="4" width="18" height="7" rx="1.6"/><rect x="3" y="13" width="18" height="7" rx="1.6"/><path d="M7 7.5h.01M7 16.5h.01"/></svg>',
  network: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="5" r="2.2"/><circle cx="5" cy="19" r="2.2"/><circle cx="19" cy="19" r="2.2"/><path d="M12 7.2v3.3M12 10.5 6.2 17M12 10.5 17.8 17"/></svg>',
  key: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="8" cy="15" r="4"/><path d="M10.9 12.1 21 2m-4 1 2.4 2.4M14 5l2.4 2.4"/></svg>',
  shield: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M12 3l7.5 3.2v5C19.5 16 16.4 19 12 21 7.6 19 4.5 16 4.5 11.2v-5z"/></svg>',
  // Solid twin of `shield`, for the backup role — a filled mark reads as a STATE that is set, next to a star
  // that is also filled when set. The outline `shield` above stays exactly as it is: nine other places use it
  // for warnings and restore actions, where an outline is right and a solid block would shout.
  "shield-fill": '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"><path d="M12 3l7.5 3.2v5C19.5 16 16.4 19 12 21 7.6 19 4.5 16 4.5 11.2v-5z"/></svg>',
  compass: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M15.8 8.2l-2 5.6-5.6 2 2-5.6z"/></svg>',
  eye: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/></svg>',
  activity: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="M3 12h4l3 8 4-16 3 8h4"/></svg>',
  msg: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/></svg>',   // a message to users (card messages)
  users: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M16 19v-1a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v1"/><circle cx="9" cy="7" r="3.4"/><path d="M22 19v-1a4 4 0 0 0-3-3.85M16 3.2a4 4 0 0 1 0 7.6"/></svg>',
  user: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M19 20v-1a5 5 0 0 0-5-5h-4a5 5 0 0 0-5 5v1"/><circle cx="12" cy="7" r="4"/></svg>',
  device: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><rect x="7" y="3" width="10" height="18" rx="2.4"/><path d="M11 18h2"/></svg>',
  android: '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M7.2 9.3h9.6v7.2a1 1 0 0 1-1 1H15v2.1a1.1 1.1 0 0 1-2.2 0V17.5h-1.6v2.1a1.1 1.1 0 0 1-2.2 0V17.5h-.8a1 1 0 0 1-1-1zM5 9.6a1.1 1.1 0 0 1 1.1 1.1v4.4a1.1 1.1 0 0 1-2.2 0v-4.4A1.1 1.1 0 0 1 5 9.6zm14 0a1.1 1.1 0 0 1 1.1 1.1v4.4a1.1 1.1 0 0 1-2.2 0v-4.4A1.1 1.1 0 0 1 19 9.6zM8.3 8.4a3.9 3.9 0 0 1 1.7-2.7l-.82-1.35a.28.28 0 0 1 .48-.28l.83 1.4a4.6 4.6 0 0 1 3 0l.83-1.4a.28.28 0 0 1 .48.28L14.0 5.7a3.9 3.9 0 0 1 1.7 2.7zm1.8-1.6a.62.62 0 1 0 0-1.24.62.62 0 0 0 0 1.24zm3.8 0a.62.62 0 1 0 0-1.24.62.62 0 0 0 0 1.24z"/></svg>',
  apple: '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M15.8 12.7c-.02-2.2 1.8-3.26 1.88-3.32-1.02-1.5-2.62-1.7-3.19-1.72-1.36-.14-2.65.8-3.34.8-.68 0-1.75-.78-2.88-.76-1.5.02-2.85.86-3.61 2.19-1.54 2.68-.4 6.65 1.1 8.83.73 1.07 1.6 2.27 2.74 2.23 1.1-.045 1.52-.71 2.85-.71 1.33 0 1.7.71 2.87.69 1.18-.02 1.93-1.09 2.65-2.16.83-1.24 1.18-2.44 1.2-2.5-.026-.01-2.3-.885-2.32-3.51zM13.6 6.35c.6-.73.995-1.74.888-2.75-.86.035-1.9.57-2.52 1.3-.55.64-1.03 1.68-.9 2.66.955.075 1.93-.49 2.53-1.21z"/></svg>',
  windows: '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M3 5.6l7.4-1.02v7.06H3zm8.3-1.14L21 3.1v8.54h-9.7zM3 12.44h7.4v7.06L3 18.44zm8.3 0H21v8.5l-9.7-1.36z"/></svg>',
  finder: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M11.8 3.8c-1.1 2.1-.9 3.4.8 4.9-1.9 1.2-2 2.7-.3 4.3-1.7 1.1-1.9 3.3.2 6.2"/><path d="M8.3 9v1.7M15.6 9v1.7"/><path d="M7.7 14.4c2.6 2.1 6.3 2.1 8.9 0"/></svg>',
  cpu: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><rect x="7" y="7" width="10" height="10" rx="1.6"/><path d="M9 1.5v3M15 1.5v3M9 19.5v3M15 19.5v3M1.5 9h3M1.5 15h3M19.5 9h3M19.5 15h3"/></svg>',
  disk: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><rect x="3" y="13" width="18" height="7" rx="2"/><path d="M5.2 13 7.5 5h9l2.3 8M7 16.5h.01"/></svg>',
  database: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>',
  clock: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5l3.2 2"/></svg>',
  "cal-day": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><rect x="3" y="4.5" width="18" height="16" rx="2"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/><rect x="10.2" y="12.4" width="3.6" height="3.6" rx="0.7" fill="currentColor" stroke="none"/></svg>',
  "cal-week": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><rect x="3" y="4.5" width="18" height="16" rx="2"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/><path d="M6.3 14h11.4" stroke-width="2.7"/></svg>',
  cal: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><rect x="3" y="4.5" width="18" height="16" rx="2"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/><path d="M7.5 13h.01M12 13h.01M16.5 13h.01M7.5 16.6h.01M12 16.6h.01M16.5 16.6h.01" stroke-width="2.3"/></svg>',
  donut: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.4"/></svg>',
  flow: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="6" cy="12" r="2.6"/><circle cx="18" cy="6" r="2.6"/><circle cx="18" cy="18" r="2.6"/><path d="M8.3 10.9 15.7 7.1M8.3 13.1 15.7 16.9"/></svg>',
  bars: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 20V12M12 20V4M19 20V15"/></svg>',
  exclaim: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7.3v5.4"/><path d="M12 16.3v.01" stroke-width="2.4"/></svg>',
  excl: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M12 3.5v11"/><path d="M12 20v.01" stroke-width="3.4"/></svg>',
  hour2: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 12 9.7 8.1"/><path d="M12 12 17 12"/></svg>',
  sun: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.3M12 19.2v2.3M2.5 12h2.3M19.2 12h2.3M5.1 5.1l1.7 1.7M17.2 17.2l1.7 1.7M18.9 5.1l-1.7 1.7M6.8 17.2l-1.7 1.7"/></svg>',
  weekcal: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3" y="5" width="18" height="15" rx="2"/><path d="M3 9.5h18M8 3v3.4M16 3v3.4"/><rect x="6.2" y="12.4" width="3.2" height="3.2" rx="0.6" fill="currentColor" stroke="none"/><rect x="10.4" y="12.4" width="3.2" height="3.2" rx="0.6" fill="currentColor" stroke="none"/><rect x="14.6" y="12.4" width="3.2" height="3.2" rx="0.6" fill="currentColor" stroke="none"/></svg>',
  monthcal: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3" y="5" width="18" height="15" rx="2"/><path d="M3 9.5h18M8 3v3.4M16 3v3.4"/><g fill="currentColor" stroke="none"><rect x="6.3" y="11.6" width="2.7" height="2.7" rx="0.5"/><rect x="10.65" y="11.6" width="2.7" height="2.7" rx="0.5"/><rect x="15" y="11.6" width="2.7" height="2.7" rx="0.5"/><rect x="6.3" y="15.4" width="2.7" height="2.7" rx="0.5"/><rect x="10.65" y="15.4" width="2.7" height="2.7" rx="0.5"/><rect x="15" y="15.4" width="2.7" height="2.7" rx="0.5"/></g></svg>',
  daycal: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3" y="5" width="18" height="15" rx="2"/><path d="M3 9.5h18M8 3v3.4M16 3v3.4"/><rect x="9.9" y="12.2" width="4.2" height="4.2" rx="0.8" fill="currentColor" stroke="none"/></svg>',
  relay: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="2"/><path d="M8.2 8.2a5.4 5.4 0 0 0 0 7.6M15.8 15.8a5.4 5.4 0 0 0 0-7.6M5.4 5.4a9.4 9.4 0 0 0 0 13.2M18.6 18.6a9.4 9.4 0 0 0 0-13.2"/></svg>',
  cascade: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4v4h5v4h5v4h6"/></svg>',
  smart: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M11 3l1.8 5.2L18 10l-5.2 1.8L11 17l-1.8-5.2L4 10l5.2-1.8z"/><path d="M18.5 14l.8 2.4 2.4.8-2.4.8-.8 2.4-.8-2.4-2.4-.8 2.4-.8z"/></svg>',
  globe: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18z"/></svg>',
  bolt: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>',
  gauge: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M12 13.5 16 9"/><path d="M4 18a9 9 0 1 1 16 0"/></svg>',
  // a rule's own settings (where it leaves by, for whom, as which address) — tuning one thing, not the app's settings
  sliders: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/></svg>',
  gear: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 13a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-2.7 1.1V20a2 2 0 1 1-4 0v-.1a1.6 1.6 0 0 0-2.7-1.1l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1A1.6 1.6 0 0 0 4.6 13H4.5a2 2 0 1 1 0-4h.1a1.6 1.6 0 0 0 1.1-2.7l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 2.7-1.1V2a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 2.7 1.1l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-1.1 2.7v.1a2 2 0 1 1 0 4z"/></svg>',
  trash: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13"/></svg>',
  link: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M10 13a4 4 0 0 0 6 .5l2-2a4 4 0 0 0-5.7-5.7l-1.2 1.1M14 11a4 4 0 0 0-6-.5l-2 2A4 4 0 0 0 11.7 18l1.2-1.1"/></svg>',
  qr: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><path d="M14 14h3v3M21 14v3M17 21h4M14 21h.01M21 21v.01M17 17h.01"/></svg>',
  doc: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/></svg>',
  // `</>` — the rule field's text view. Round joins and the same 2px stroke as the rest of the set, so it
  // sits beside the drag grip without reading as a different family.
  code: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8.5 7.5L4 12l4.5 4.5M15.5 7.5L20 12l-4.5 4.5M13.5 4.5l-3 15"/></svg>',
  // OS/platform brand glyphs (Android/iOS/Windows/macOS from the sub-page picker; Linux = Simple Icons Tux) — viewBox-only, CSS-sized
  os_android: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7.2 9.3h9.6v7.2a1 1 0 0 1-1 1H15v2.1a1.1 1.1 0 0 1-2.2 0V17.5h-1.6v2.1a1.1 1.1 0 0 1-2.2 0V17.5h-.8a1 1 0 0 1-1-1zM5 9.6a1.1 1.1 0 0 1 1.1 1.1v4.4a1.1 1.1 0 0 1-2.2 0v-4.4A1.1 1.1 0 0 1 5 9.6zm14 0a1.1 1.1 0 0 1 1.1 1.1v4.4a1.1 1.1 0 0 1-2.2 0v-4.4A1.1 1.1 0 0 1 19 9.6zM8.3 8.4a3.9 3.9 0 0 1 1.7-2.7l-.82-1.35a.28.28 0 0 1 .48-.28l.83 1.4a4.6 4.6 0 0 1 3 0l.83-1.4a.28.28 0 0 1 .48.28L14 5.7a3.9 3.9 0 0 1 1.7 2.7zm1.8-1.6a.62.62 0 1 0 0-1.24.62.62 0 0 0 0 1.24zm3.8 0a.62.62 0 1 0 0-1.24.62.62 0 0 0 0 1.24z"/></svg>',
  os_ios: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M15.8 12.7c-.02-2.2 1.8-3.26 1.88-3.32-1.02-1.5-2.62-1.7-3.19-1.72-1.36-.14-2.65.8-3.34.8-.68 0-1.75-.78-2.88-.76-1.5.02-2.85.86-3.61 2.19-1.54 2.68-.4 6.65 1.1 8.83.73 1.07 1.6 2.27 2.74 2.23 1.1-.045 1.52-.71 2.85-.71 1.33 0 1.7.71 2.87.69 1.18-.02 1.93-1.09 2.65-2.16.83-1.24 1.18-2.44 1.2-2.5-.026-.01-2.3-.885-2.32-3.51zM13.6 6.35c.6-.73.995-1.74.888-2.75-.86.035-1.9.57-2.52 1.3-.55.64-1.03 1.68-.9 2.66.955.075 1.93-.49 2.53-1.21z"/></svg>',
  os_windows: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 5.6l7.4-1.02v7.06H3zm8.3-1.14L21 3.1v8.54h-9.7zM3 12.44h7.4v7.06L3 18.44zm8.3 0H21v8.5l-9.7-1.36z"/></svg>',
  os_macos: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M11.8 3.8c-1.1 2.1-.9 3.4.8 4.9-1.9 1.2-2 2.7-.3 4.3-1.7 1.1-1.9 3.3.2 6.2"/><path d="M8.3 9v1.7M15.6 9v1.7"/><path d="M7.7 14.4c2.6 2.1 6.3 2.1 8.9 0"/></svg>',
  os_linux: '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M12.504 0c-.155 0-.315.008-.48.021-4.226.333-3.105 4.807-3.17 6.298-.076 1.092-.3 1.953-1.05 3.02-.885 1.051-2.127 2.75-2.716 4.521-.278.832-.41 1.684-.287 2.489a.424.424 0 00-.11.135c-.26.268-.45.6-.663.839-.199.199-.485.267-.797.4-.313.136-.658.269-.864.68-.09.189-.136.394-.132.602 0 .199.027.4.055.536.058.399.116.728.04.97-.249.68-.28 1.145-.106 1.484.174.334.535.47.94.601.81.2 1.91.135 2.774.6.926.466 1.866.67 2.616.47.526-.116.97-.464 1.208-.946.587-.003 1.23-.269 2.26-.334.699-.058 1.574.267 2.577.2.025.134.063.198.114.333l.003.003c.391.778 1.113 1.132 1.884 1.071.771-.06 1.592-.536 2.257-1.306.631-.765 1.683-1.084 2.378-1.503.348-.199.629-.469.649-.853.023-.4-.2-.811-.714-1.376v-.097l-.003-.003c-.17-.2-.25-.535-.338-.926-.085-.401-.182-.786-.492-1.046h-.003c-.059-.054-.123-.067-.188-.135a.357.357 0 00-.19-.064c.431-1.278.264-2.55-.173-3.694-.533-1.41-1.465-2.638-2.175-3.483-.796-1.005-1.576-1.957-1.56-3.368.026-2.152.236-6.133-3.544-6.139zm.529 3.405h.013c.213 0 .396.062.584.198.19.135.33.332.438.533.105.259.158.459.166.724 0-.02.006-.04.006-.06v.105a.086.086 0 01-.004-.021l-.004-.024a1.807 1.807 0 01-.15.706.953.953 0 01-.213.335.71.71 0 00-.088-.042c-.104-.045-.198-.064-.284-.133a1.312 1.312 0 00-.22-.066c.05-.06.146-.133.183-.198.053-.128.082-.264.088-.402v-.02a1.21 1.21 0 00-.061-.4c-.045-.134-.101-.2-.183-.333-.084-.066-.167-.132-.267-.132h-.016c-.093 0-.176.03-.262.132a.8.8 0 00-.205.334 1.18 1.18 0 00-.09.4v.019c.002.089.008.179.02.267-.193-.067-.438-.135-.607-.202a1.635 1.635 0 01-.018-.2v-.02a1.772 1.772 0 01.15-.768c.082-.22.232-.406.43-.533a.985.985 0 01.594-.2zm-2.962.059h.036c.142 0 .27.048.399.135.146.129.264.288.344.465.09.199.14.4.153.667v.004c.007.134.006.2-.002.266v.08c-.03.007-.056.018-.083.024-.152.055-.274.135-.393.2.012-.09.013-.18.003-.267v-.015c-.012-.133-.04-.2-.082-.333a.613.613 0 00-.166-.267.248.248 0 00-.183-.064h-.021c-.071.006-.13.04-.186.132a.552.552 0 00-.12.27.944.944 0 00-.023.33v.015c.012.135.037.2.08.334.046.134.098.2.166.268.01.009.02.018.034.024-.07.057-.117.07-.176.136a.304.304 0 01-.131.068 2.62 2.62 0 01-.275-.402 1.772 1.772 0 01-.155-.667 1.759 1.759 0 01.08-.668 1.43 1.43 0 01.283-.535c.128-.133.26-.2.418-.2zm1.37 1.706c.332 0 .733.065 1.216.399.293.2.523.269 1.052.468h.003c.255.136.405.266.478.399v-.131a.571.571 0 01.016.47c-.123.31-.516.643-1.063.842v.002c-.268.135-.501.333-.775.465-.276.135-.588.292-1.012.267a1.139 1.139 0 01-.448-.067 3.566 3.566 0 01-.322-.198c-.195-.135-.363-.332-.612-.465v-.005h-.005c-.4-.246-.616-.512-.686-.71-.07-.268-.005-.47.193-.6.224-.135.38-.271.483-.336.104-.074.143-.102.176-.131h.002v-.003c.169-.202.436-.47.839-.601.139-.036.294-.065.466-.065zm2.8 2.142c.358 1.417 1.196 3.475 1.735 4.473.286.534.855 1.659 1.102 3.024.156-.005.33.018.513.064.646-1.671-.546-3.467-1.089-3.966-.22-.2-.232-.335-.123-.335.59.534 1.365 1.572 1.646 2.757.13.535.16 1.104.021 1.67.067.028.135.06.205.067 1.032.534 1.413.938 1.23 1.537v-.043c-.06-.003-.12 0-.18 0h-.016c.151-.467-.182-.825-1.065-1.224-.915-.4-1.646-.336-1.77.465-.008.043-.013.066-.018.135-.068.023-.139.053-.209.064-.43.268-.662.669-.793 1.187-.13.533-.17 1.156-.205 1.869v.003c-.02.334-.17.838-.319 1.35-1.5 1.072-3.58 1.538-5.348.334a2.645 2.645 0 00-.402-.533 1.45 1.45 0 00-.275-.333c.182 0 .338-.03.465-.067a.615.615 0 00.314-.334c.108-.267 0-.697-.345-1.163-.345-.467-.931-.995-1.788-1.521-.63-.4-.986-.87-1.15-1.396-.165-.534-.143-1.085-.015-1.645.245-1.07.873-2.11 1.274-2.763.107-.065.037.135-.408.974-.396.751-1.14 2.497-.122 3.854a8.123 8.123 0 01.647-2.876c.564-1.278 1.743-3.504 1.836-5.268.048.036.217.135.289.202.218.133.38.333.59.465.21.201.477.335.876.335.039.003.075.006.11.006.412 0 .73-.134.997-.268.29-.134.52-.334.74-.4h.005c.467-.135.835-.402 1.044-.7zm2.185 8.958c.037.6.343 1.245.882 1.377.588.134 1.434-.333 1.791-.765l.211-.01c.315-.007.577.01.847.268l.003.003c.208.199.305.53.391.876.085.4.154.78.409 1.066.486.527.645.906.636 1.14l.003-.007v.018l-.003-.012c-.015.262-.185.396-.498.595-.63.401-1.746.712-2.457 1.57-.618.737-1.37 1.14-2.036 1.191-.664.053-1.237-.2-1.574-.898l-.005-.003c-.21-.4-.12-1.025.056-1.69.176-.668.428-1.344.463-1.897.037-.714.076-1.335.195-1.814.12-.465.308-.797.641-.984l.045-.022zm-10.814.049h.01c.053 0 .105.005.157.014.376.055.706.333 1.023.752l.91 1.664.003.003c.243.533.754 1.064 1.189 1.637.434.598.77 1.131.729 1.57v.006c-.057.744-.48 1.148-1.125 1.294-.645.135-1.52.002-2.395-.464-.968-.536-2.118-.469-2.857-.602-.369-.066-.61-.2-.723-.4-.11-.2-.113-.602.123-1.23v-.004l.002-.003c.117-.334.03-.752-.027-1.118-.055-.401-.083-.71.043-.94.16-.334.396-.4.69-.533.294-.135.64-.202.915-.47h.002v-.002c.256-.268.445-.601.668-.838.19-.201.38-.336.663-.336zm7.159-9.074c-.435.201-.945.535-1.488.535-.542 0-.97-.267-1.28-.466-.154-.134-.28-.268-.373-.335-.164-.134-.144-.333-.074-.333.109.016.129.134.199.2.096.066.215.2.36.333.292.2.68.467 1.167.467.485 0 1.053-.267 1.398-.466.195-.135.445-.334.648-.467.156-.136.149-.267.279-.267.128.016.034.134-.147.332a8.097 8.097 0 01-.69.468zm-1.082-1.583V5.64c-.006-.02.013-.042.029-.05.074-.043.18-.027.26.004.063 0 .16.067.15.135-.006.049-.085.066-.135.066-.055 0-.092-.043-.141-.068-.052-.018-.146-.008-.163-.065zm-.551 0c-.02.058-.113.049-.166.066-.047.025-.086.068-.14.068-.05 0-.13-.02-.136-.068-.01-.066.088-.133.15-.133.08-.031.184-.047.259-.005.019.009.036.03.03.05v.02h.003z"/></svg>',
};
export const Ic = ({ i }) => html`<span class="ic" dangerouslySetInnerHTML=${{ __html: ICON[i] || "" }}></span>`;

// A titled, icon-headed group panel — the primary way related info is clustered
// (server details / health / vitals / config). tone tints the icon square.
export function Panel({ icon, title, count, actions, tone, children, pad, lead }) {
  return html`<section class="panel">
    <div class="panel-head">
      ${icon ? html`<span class=${"panel-ic" + (tone ? " t-" + tone : "")}><${Ic} i=${icon}/></span>` : null}
      <h3>${title}</h3>${count != null ? html`<span class="panel-count">${count}</span>` : null}
      ${lead || null}<span class="grow"></span>${actions || null}
    </div>
    <div class=${"panel-body" + (pad === false ? " flush" : "")}>${children}</div>
  </section>`;
}

// ───────────────────────── toasts (imperative; outside the Preact tree) ─────────────────────────
export function toast(msg, kind = "info", ms = 5500) {
  const host = $("#toasts"); if (!host) return;
  const t = document.createElement("div");
  t.className = "toast " + kind;
  t.innerHTML = (ICON[kind] || ICON.info) + "<span>" + esc(msg) + "</span>";
  host.appendChild(t);
  setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 250); }, ms);
}
// The "type <name> to confirm" label above a destructive sheet's input. Shared: three delete sheets use it
// (peer/user, interface, turn-proxy) and it lived private in sheets-crud.js, so the other two threw a
// ReferenceError the moment they rendered — a delete dialog that could not open at all.
// The phrase the operator has to retype, rendered so they can just take it: clicking the word (or the copy
// mark beside it) puts it on the clipboard. Retyping a phrase is the point of the gate — copying it is not a
// way around that, it is the same deliberate act without the typos, and it is the only way a phrase in a
// language the operator does not use is reachable at all.
export function ConfirmPhrase({ phrase, bold }) {
  return html`<button type="button" class="ctype-copy" title=${T("Copy")}
    onClick=${e => { e.preventDefault(); e.stopPropagation(); copy(phrase, T("Phrase copied")); }}>
    <span class=${bold ? "mono b" : "mono"}>${phrase}</span><${Ic} i="copy"/></button>`;
}
export function typeToConfirm(phrase) {
  const [a, b] = Tsplit("Type {phrase} to confirm", "phrase");
  return html`<${Fragment}>${a}<${ConfirmPhrase} phrase=${phrase}/>${b}<//>`;
}
export function copy(text, what) { navigator.clipboard.writeText(text); toast((what || T("Copied")) + ".", "ok", 1500); }

// ───────────────────────── mutations (optimistic, status-on-failure) ─────────────────────────
//
// Single funnel for every write. The optimistic `patch` (if given) is applied to the store
// immediately so the UI reacts instantly; the API call runs; on success the patch is kept until
// the next poll supersedes it (no blink); on failure it's reverted and an *explained* error is
// pinned to the row (rowErrors[key]) plus a toast. A safety timeout clears a stuck op and resyncs.
// Verify-only actions (create / rekey / anything revealing a secret) simply pass no `patch`.
let _mutSeq = 0;
// Optimistically claim an observed-but-unclaimed peer: write the roster entry the server is about to create,
// so apply() re-derives it out of the orphans table and into the peers grid on the click instead of a poll
// later. The id is a placeholder — the server assigns the real one, and the next poll supersedes this whole
// overlay — so nothing downstream may key off it.
export function adoptOrphanPatch(o) {
  return s => {
    const target = { node: o.node, iface: o.iface, ip: (o.allowed_ips || "").split("/")[0] };
    const peers = (s.roster && s.roster.peers) || {};
    const mine = Object.entries(peers).find(([, p]) => p && p.pubkey === o.pubkey);
    if (mine) {                                   // known peer gaining a deployment → just add the target
      const p = mine[1];
      if (!(p.targets || []).some(t => t && t.node === target.node && t.iface === target.iface))
        p.targets = (p.targets || []).concat([target]);
      return;
    }
    peers["adopting:" + o.node + "|" + o.iface + "|" + o.pubkey] = {
      user_id: null, title: "", pubkey: o.pubkey, psk: o.preshared_key || "",
      targets: [target], created_at: panelNowS(),   // the grace window this is judged against runs on the PANEL's clock (reconcile.js)
    };
  };
}
export function mutate({ key, patch, call, onOk, timeout = 8000 }) {
  const id = "m" + (++_mutSeq);
  if (key) delete Store.rowErrors[key];
  if (patch) { Store.pending[id] = { apply: patch, done: false }; }
  if (patch || key) Store.apply();
  const timer = setTimeout(() => { if (Store.pending[id]) { delete Store.pending[id]; Store.poll().catch(() => {}); } }, timeout);
  return (async () => {
    let r;
    try { r = await call(); }
    catch (e) { r = { ok: false, error: String((e && e.message) || e) }; }
    clearTimeout(timer);
    if (!r || !r.ok) {
      delete Store.pending[id];                                  // revert optimistic change
      if (key) Store.rowErrors[key] = { msg: (r && (srvText(r) || r.code)) || T("request failed"), at: Date.now() };
      Store.apply();
      toast((r && (srvText(r) || r.code)) || T("Action failed."), "err", 4500);
      return r || { ok: false };
    }
    if (key) delete Store.rowErrors[key];
    if (onOk) { try { onOk(r); } catch (_) {} }
    if (Store.pending[id]) Store.pending[id].done = true;        // keep applied until the next poll supersedes
    await Store.poll().catch(() => {});
    return r;
  })();
}
// ── a sheet's Save waits for the panel (q189 SPA-3, the root) ──
// Sheets closed on Save and sent the change afterwards, so a refusal was a toast over a closed sheet and every edit in it was
// gone. `sheetSend` sends FIRST and returns the panel's answer: a refusal is said in the sheet, in the panel's own words
// (`setErr`, shown by Sheet's `err`), with every edit still there; only an accepted save goes on to close it. No rule of the
// panel's is copied here — the panel judges, the sheet reports.
export async function sheetSend(call, setErr, setBusy) {
  if (setBusy) setBusy(true);
  if (setErr) setErr("");
  let r;
  try { r = await call(); } catch (e) { r = { ok: false, error: String((e && e.message) || e) }; }
  if (setBusy) setBusy(false);
  if (!r || !r.ok) { if (setErr) setErr(srvText(r) || (r && r.code) || T("save failed")); return r || { ok: false }; }
  return r;
}
export function rowError(key) { return Store.rowErrors[key] || null; }
export function dismissError(key) { if (Store.rowErrors[key]) { delete Store.rowErrors[key]; Store.apply(); } }

// ───────────────────────── modal ─────────────────────────
// Modal STACK. openModal replaces the current top (so every legacy single-modal flow behaves exactly
// as before — the stack is just length 1), pushModal stacks a CHILD over its parent (parent stays
// open behind it), closeModal pops back to the parent. _stack is a synchronous mirror of the state.
let _setStack = () => {};
let _stack = [];
let _modalSeq = 0;   // bumps on every open/close — lets a confirm tell if onConfirm replaced the modal
let _onStack = null;   // a phone: attachBackCloses keeps one history entry per open sheet
function _applyStack(next) { _stack = next; _modalSeq++; _setStack(next); if (_onStack) _onStack(next.length); }
export function openModal(node) { _applyStack(_stack.length ? [..._stack.slice(0, -1), node] : [node]); }
export function pushModal(node) { _applyStack([..._stack, node]); }
function _blurActive() { requestAnimationFrame(() => { const a = document.activeElement; if (a && a.blur && a.tagName !== "BODY") a.blur(); }); }
export function closeModal() { _applyStack(_stack.slice(0, -1)); _blurActive(); }   // drop the focus ring the trigger regains on ESC/close
export function closeAllModals() { _applyStack([]); _blurActive(); }
// Close the top `n` frames. Deleting a thing has to take down every modal that is ABOUT that thing and no
// more: the peer view you deleted from is a view of something that no longer exists, but the user's-peers
// modal underneath it is a list that is still perfectly valid — and closing that too dumped the operator
// back to the screen after every single delete. `closeAllModals` is the blunt version of this and stays for
// the cases that really do mean "empty the stack".
export function closeModals(n) { _applyStack(_stack.slice(0, Math.max(0, _stack.length - Math.max(1, n | 0)))); _blurActive(); }
let _sheetStack = [];   // mounted Sheet tokens (LIFO) — only the topmost handles Esc/Enter/Tab

// Row activation: a single click runs `fn` after a short delay; a double click cancels that and runs `dbl`
// instead (open the QR modal). Clicks on interactive children (buttons/links/inputs/the assign combo) pass
// through untouched. One shared timer is enough — a person clicks one row at a time.
let _rowClickT = null;
const _rowInteractive = e => !!(e.target.closest && e.target.closest("button, a, input, select, textarea, label, .assigncell, .rowacts, .selwrap, .tg-gw"));
export function rowSingle(e, fn) { if (_rowInteractive(e)) return; clearTimeout(_rowClickT); _rowClickT = setTimeout(() => { _rowClickT = null; fn(); }, 200); }
export function rowDouble(e, fn) { if (_rowInteractive(e)) return; clearTimeout(_rowClickT); _rowClickT = null; fn(); }
export const rowNoSelect = e => { if (e.detail > 1) e.preventDefault(); };   // stop the 2nd click of a double-click from selecting the row text

// Minimal portal — renders children into a body-level node. A position:fixed popover that lives inside a
// card paints BEHIND a later sibling once its own card forms a stacking context (turn cards lift with a
// transform on hover; a `.down` card carries opacity:.5) — z-index can't rescue it across contexts.
// Rendering at <body> escapes every ancestor context. Preact core has no createPortal, so we drive a
// detached container with render().
/* The content render is a LAYOUT effect, and that is not a preference — with a passive effect this portal
   silently drops EVERY SECOND update. Reproduced in isolation: a component rendering the same counter inline
   and through this portal went 1,1,3,3,5 in the portal against 1,2,3,4,5 inline. Preact debounces passive
   effects into an after-paint flush, and calling render() from inside that flush re-enters the queue it is
   draining, which swallows one pass; a layout effect runs synchronously inside the commit and lands every
   time. The mount effect that appends the host stays passive — layout effects run first, so the content is
   already in the detached div when it is attached, which is one fewer reflow, not a problem.
   Every popover in the panel is this component, so the catalog search used to show the results for the
   keystroke before last whenever you stopped typing on an even one. */
export function Portal({ children }) {
  const host = useRef(null);
  if (!host.current) host.current = document.createElement("div");
  useEffect(() => { const el = host.current; document.body.appendChild(el); return () => { render(null, el); el.remove(); }; }, []);
  useLayoutEffect(() => { render(children, host.current); });
  return null;
}

// Generic hover/click bubble (the DepBadge mechanics, reusable): hover opens, click pins (touch),
// position:fixed anchored to the trigger so overflow:hidden can't clip it. The bubble is PORTALED to
// <body> so it floats above sibling cards regardless of their stacking contexts.
// hoverOnly: no click-to-pin — clicks fall through to whatever the trigger sits inside (e.g. a card link),
// so a badge can show a hover bubble AND still navigate on click.
// While a custom bubble is open the browser must not ALSO pop its native tooltip. The trigger usually
// sits inside something that carries one — a peer row's "Double-click for QR / configs" — and often
// carries its own as well; both are redundant beside the bubble and the native one covers it. A title
// cannot be suppressed in CSS, so park every `title` on the trigger's ancestors AND inside its own
// subtree for as long as the bubble shows, and put them all back when it closes.
/* See parkTitles in js/screen-nodes.js — the same rule for the innerHTML header bubbles, which have no ref
   to hang an effect on. Keep the two in step. */
function useNoNativeTitle(ref, active) {
  useEffect(() => {
    if (!active || !ref.current) return;
    const parked = [];
    const park = el => {
      if (el && el.hasAttribute && el.hasAttribute("title")) { parked.push([el, el.getAttribute("title")]); el.removeAttribute("title"); }
    };
    for (let el = ref.current; el && el !== document.body; el = el.parentElement) park(el);
    ref.current.querySelectorAll("[title]").forEach(park);
    return () => parked.forEach(([el, v]) => { try { el.setAttribute("title", v); } catch (_) { /* gone with the row */ } });
  }, [active]);
}

// `children` may be a function: it is handed `close`, for a bubble that carries its own close control.
export function Popover({ trigger, cls, popCls, alignRight, children, hoverOnly, autoOpen, clickOnly }) {   // flipFit: now every bubble's behaviour (callers may still pass it)
  const [open, setOpen] = useState(false), [pinned, setPinned] = useState(!!autoOpen), [pos, setPos] = useState(null);
  const ref = useRef(null), popRef = useRef(null), closeT = useRef(null);
  const show = open || pinned;
  const cancelClose = () => clearTimeout(closeT.current);
  const scheduleClose = () => { cancelClose(); closeT.current = setTimeout(() => setOpen(false), 140); };
  // alignRight: anchor the popover's left to the trigger's RIGHT edge, then translateX(-100%) so its own right
  // edge lines up there (under the value, not the label) — scrollbar-proof, no width guessing.
  // ⚠️ EVERY BUBBLE STAYS ON SCREEN. Flipping above was opt-in (`flipFit`), so a bubble whose trigger sat low — the user
  // configs window's footer counts, measured on a 834px viewport: trigger at 807–829, bubble placed at top 836 — opened
  // wholly below the fold, and at a small window that was most of them (operator, 2026-09-17). Now: below when it fits, above
  // when it does not and above has more room, and when neither side holds it the height is capped to the room (the bubble
  // scrolls). The size is the bubble's REAL one, measured once it has rendered — the first pass can only guess.
  const place = () => { const el = ref.current; if (!el) return; const r = el.getBoundingClientRect();
    const pop = popRef.current, M = 8, vw = window.innerWidth, vh = window.innerHeight;
    let ph = 340, pw = 300;
    if (pop) {                                  // its natural height: without the cap a previous placement put on it
      const cap = pop.style.maxHeight; pop.style.maxHeight = ""; ph = pop.offsetHeight; pw = pop.offsetWidth; pop.style.maxHeight = cap;
    }
    const below = vh - r.bottom - 6 - M, above = r.top - 6 - M;
    const flip = ph > below && above > below;
    const room = Math.max(60, Math.floor(flip ? above : below));
    const maxH = ph > room ? room : 0;
    let left = alignRight ? Math.min(Math.max(r.right + 3, M + pw), vw - M) : Math.max(M, Math.min(r.left, vw - pw - M));
    left = Math.round(left);
    const top = Math.round(flip ? r.top - 6 : r.bottom + 6);
    setPos(p => (p && p.left === left && p.top === top && p.flip === flip && p.maxH === maxH) ? p : { left, top, flip, maxH }); };
  // the second pass: once the bubble exists its real size decides; setPos above returns the SAME object when nothing moved, so
  // this settles in one step instead of re-rendering for ever
  // ⚠️ AND AGAIN WHENEVER THE BUBBLE ITSELF CHANGES SIZE. Its content can grow after it opened — "+194 more" re-renders only the
  // list inside, never this component — and a bubble placed for its folded size then grew off the window: measured at 1024×640,
  // 200 devices unfolded to 320px (.onlpop's 50vh cap) from top 349, bottom 669. Observing the element re-places it on any
  // change of its own size; placing again returns the same state when nothing moved, so the observer settles.
  const roRef = useRef(null);
  useLayoutEffect(() => {
    if (show && pos && popRef.current) place();
    const el = show ? popRef.current : null;
    if (roRef.current && roRef.current.el !== el) { roRef.current.ro.disconnect(); roRef.current = null; }
    if (el && !roRef.current && typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(() => place()); ro.observe(el); roRef.current = { ro, el };
    }
  });
  useEffect(() => () => { if (roRef.current) roRef.current.ro.disconnect(); }, []);
  useEffect(() => {
    if (!show) return; place();
    const onMove = () => place();
    // ⚠️ THE DISMISSING TAP MUST NOT ALSO REACH WHAT IS UNDERNEATH. A pinned popover inside a
    // modal is the top layer; if the tap that closes it also lands on the sheet backdrop the
    // operator loses both at once. Eat the click this pointerdown precedes, once.
    const onDoc = e => { const t = e.target;
      if ((ref.current && ref.current.contains(t)) || (popRef.current && popRef.current.contains(t))) return;
      setPinned(false); setOpen(false);
      const eat = e2 => { e2.stopPropagation(); e2.preventDefault(); };
      document.addEventListener("click", eat, true);
      setTimeout(() => document.removeEventListener("click", eat, true), 350);
    };
    // ESCAPE CLOSES A PINNED BUBBLE, and only the bubble. On `window` in the capture phase so it runs before a Sheet's
    // own Escape (document, capture) — otherwise the key meant for the bubble closed the whole sheet behind it.
    // ⚠️ …BUT ONLY WHILE THE BUBBLE IS THE TOP LAYER. Running first, it also took the Escape meant for a Sheet or a
    // confirm opened on top of it (from inside the bubble, or by code) and for an open dropdown, which then needed a
    // second press. So it stands aside when the modal stack has grown since it was pinned, or a dropdown is open —
    // that layer's own handler gets the key (the same test the Sheet makes).
    const depthAtPin = modalDepth();
    const onEsc = e => {
      if (e.key !== "Escape") return;
      if (modalDepth() !== depthAtPin) return;
      if (document.querySelector(".ddpop")) return;     // a dropdown is open (it portals to <body>) — its Escape first
      e.stopPropagation(); e.preventDefault(); setPinned(false); setOpen(false);
    };
    window.addEventListener("scroll", onMove, true); window.addEventListener("resize", onMove);
    if (pinned) { document.addEventListener("pointerdown", onDoc, true); window.addEventListener("keydown", onEsc, true); }
    return () => { window.removeEventListener("scroll", onMove, true); window.removeEventListener("resize", onMove); document.removeEventListener("pointerdown", onDoc, true); window.removeEventListener("keydown", onEsc, true); };
  }, [show, pinned]);
  useEffect(() => () => clearTimeout(closeT.current), []);
  useNoNativeTitle(ref, show);
  return html`<span class=${(cls || "") + (show ? " on" : "")} ref=${ref}
    onClick=${hoverOnly && !isMobile() ? null : (e => {
      // a phone has no hover: a hover-only bubble is a tap's, PINNED — opened by the emulated hover it closed on a swipe while
      // the phone still counted the finger as hovering, and the next tap opened nothing (operator, 2026-10-29). A link or a
      // button inside keeps its own tap, and the tap still reaches the row around it as the hover's did.
      // A trigger with an action of its own (a gateway chip, role=button) is that action's, too (F10).
      if (hoverOnly) { if (!e.target.closest("a, button, [role=button]") && !(ref.current && ref.current.querySelector("button, [role=button]"))) setPinned(p => !p); return; }
      e.stopPropagation(); e.preventDefault(); setPinned(p => !p); })}
    onMouseEnter=${clickOnly || (hoverOnly && isMobile()) ? null : () => { cancelClose(); setOpen(true); }} onMouseLeave=${clickOnly ? null : scheduleClose}>${trigger}
    ${show && pos ? html`<${Portal}><div ref=${popRef} class=${"deppop onlpop " + (popCls || "") + (pos.flip ? " flip" : "")} style=${"left:" + pos.left + "px;top:" + pos.top + "px;transform:" + (alignRight ? "translateX(-100%)" : "") + (pos.flip ? " translateY(-100%)" : "") + (pos.maxH ? ";max-height:" + pos.maxH + "px;overflow:auto" : "")}
      onClick=${e => e.stopPropagation()} onMouseEnter=${cancelClose} onMouseLeave=${scheduleClose}>${typeof children === "function"
        ? children(() => { setPinned(false); setOpen(false); }) : children}</div><//>` : null}
  </span>`;
}

// A phone has no hover, and about 700 values of the panel live in a `title=` (MOBILE-PLAN hook 5): a status badge's reason, a
// version chip's "ahead", a mesh row's numbers. One delegated tap, mobile only, shows the tapped element's title in the docked
// bubble. A tap that belongs to something else never does: on a link, a button, a field, or anything with a pointer cursor (a
// clickable row or card) the tap is that thing's, and a title-less tap anywhere just closes the bubble.
// A phone's Back closes what is on top — a QR, a bubble, a sheet — and leaves the page under it where it was (operator, 2026-10-29:
// "must close the slider, not go back to the previous page"). Every sheet opened pushes an entry with the same address, so each
// Back has one to take, however deep the sheets are nested ("the next one just minimizes the browser"). A sheet closed by its X
// or a swipe leaves its entry behind: a Back that lands on one with nothing open goes on back by itself, never a dead press. A
// bubble or a QR has no entry of its own: the address the page had is put back (pushState fires no event) and the hashchange
// that back navigation fires is eaten before the router sees it. Nothing open → Back is the browser's.
export function attachBackCloses() {
  let url = location.href, eat = false, depth = 0;
  _onStack = n => { if (n > depth) for (; depth < n; depth++) history.pushState({ swgSheet: depth + 1 }, ""); else depth = n; };
  window.addEventListener("popstate", () => {
    const qr = document.querySelector(".qr-overlay"), pop = document.querySelector(".deppop"), cat = document.querySelector(".catpick-pop .pop-x");
    if (cat) { if (location.href !== url) { eat = true; history.pushState(history.state, "", url); } cat.click(); return; }   // a routing field's search
    if (!qr && !pop && !_stack.length && !document.querySelector(".osapp-menu")) {
      if (location.href === url) history.back();   // a closed sheet's entry left behind: not a page, step past it
      return;
    }
    // what this Back took: the top sheet's own entry when the address did not change, a page's when it did (no sheet entry left)
    const tookSheet = location.href === url;
    if (!tookSheet) { eat = true; history.pushState(history.state, "", url); }
    // a layer inside a sheet (a client app menu, a QR, a bubble) has no entry of its own: the sheet gets back the one this took (F55)
    const giveBack = () => { if (tookSheet && _stack.length) history.pushState({ swgSheet: depth }, ""); };
    if (document.querySelector(".osapp-menu")) { document.dispatchEvent(new CustomEvent("m-outside-tap")); giveBack(); return; }   // F4
    if (qr) { qr.click(); giveBack(); return; }
    if (pop) { if (pop.classList.contains("m-titletap")) pop.remove(); else window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true })); giveBack(); return; }
    // the top sheet, through its GUARDED close — the X's, the swipe's and Esc's — so unsaved edits ask first (F51). Its entry is the
    // one this Back took; a sheet that stays (it asked, in place) gets one back, and a confirm it opened gets its own.
    depth = Math.max(0, _stack.length - 1);
    const top = _sheetStack[_sheetStack.length - 1];
    if (top && top.close) top.close(); else closeModal();
    queueMicrotask(() => { if (_stack.length > depth) _onStack(_stack.length); });
  });
  window.addEventListener("hashchange", e => {
    if (eat) { eat = false; e.stopImmediatePropagation(); return; }
    url = location.href;
  }, true);
}

// A phone: the visible part of the page (above the keyboard) as --m-vvt / --m-vvh, for what is docked to it rather than to the
// layout viewport the keyboard does not shrink (m/m.css: a routing field's search)
export function attachViewportVars() {
  const v = window.visualViewport, root = document.documentElement;
  // --m-kbpad: the keyboard is up (the visible page much shorter than the window) — what is pinned to its bottom stands clear of a
  // browser bar laid over that edge (Brave, measured on the operator's phone: ~30 px)
  const set = () => { const h = v ? v.height : innerHeight;
    root.style.setProperty("--m-vvt", (v ? v.offsetTop : 0) + "px"); root.style.setProperty("--m-vvh", h + "px");
    root.style.setProperty("--m-kbpad", innerHeight - h > 150 ? "36px" : "0px"); };
  set(); if (v) { v.addEventListener("resize", set); v.addEventListener("scroll", set); }
}

export function attachTitleTaps() {
  let bub = null;
  const drop = () => { if (bub) { bub.remove(); bub = null; } };
  document.addEventListener("click", e => {
    const t = e.target;
    if (bub && bub.contains(t)) return;
    drop();
    if (!t || !t.closest || t.closest(".deppop")) return;
    let el = null;
    for (let n = t; n && n !== document.body; n = n.parentElement) {
      if (n.matches("a, button, input, select, textarea, label, summary, [role=button], [contenteditable]")) return;
      if (getComputedStyle(n).cursor === "pointer") return;
      if (!el && n.getAttribute("title")) el = n;
    }
    if (!el) return;
    // a tag that names itself (an interface's protocol badge — "AWG 3.1" titled "AmneziaWG 3.1") says nothing new: no bubble
    // (operator, 2026-10-29: "that slider is useless")
    if (el.matches(".tg, .iftype, .tag, .capb, .ce-tag")) return;
    bub = document.createElement("div");
    bub.className = "deppop m-titletap";
    bub.setAttribute("role", "status");
    bub.textContent = el.getAttribute("title");
    document.body.appendChild(bub);
  });
  window.addEventListener("hashchange", drop);
}

// A row whose actions sit behind a left swipe says so (operator, 2026-10-29: "something for users to understand they can slide
// left"): a grab bar on its right edge (m/m.css), and the first few times a list with such rows opens, its top row slides open
// a little and back. Counted per device (localStorage), so it teaches and then stops.
const SWIPE_ROW = ".urow > .urow-head:has(.u-acts), table.peergrid > tbody > tr.clk:has(.rowacts), .attn-row:has(.attn-acts), .acthist .act-row:has(> .iconbtn.danger)";
export function attachSwipePeek() {
  const peek = () => setTimeout(() => {
    let n = 0;
    try { n = +(localStorage.getItem("swg-peek") || 0); } catch (_) { return; }
    const row = n < 3 && [...document.querySelectorAll(SWIPE_ROW)].find(r => { const b = r.getBoundingClientRect(); return b.height && b.top > 60 && b.bottom < innerHeight - 80; });
    if (!row || document.querySelector(".overlay.show")) return;
    try { localStorage.setItem("swg-peek", String(n + 1)); } catch (_) {}
    row.style.scrollSnapType = "none";                       // a snap point would swallow a part-way slide
    row.scrollTo({ left: 76, behavior: "smooth" });
    setTimeout(() => { row.scrollTo({ left: 0, behavior: "smooth" }); setTimeout(() => { row.style.scrollSnapType = ""; }, 500); }, 750);
  }, 1200);
  window.addEventListener("hashchange", peek);
  peek();
  // the ⋮ in a closed row's right lane (m/m.css) opens it, as the swipe does — and nothing under it opens
  document.addEventListener("click", e => {
    const row = e.target && e.target.closest && e.target.closest(SWIPE_ROW);
    if (!row || row.scrollLeft > 4 || e.target.closest("button, a, input, .iconbtn")) return;
    if (row.getBoundingClientRect().right - e.clientX > 26) return;
    e.preventDefault(); e.stopPropagation();
    row.scrollTo({ left: row.scrollWidth, behavior: "smooth" });
  }, true);
}

// A phone draws a bubble as a sheet at the bottom (m/m.css), so it closes the way a sheet does: dragged down by more than
// 70 px, or flicked (operator, 2026-10-29: "swiping down doesn't close this"). A pinned one closes on its own Escape, one a
// tap opened as a hover on its mouseleave (Popover), and a bubble drawn by the title tap is simply removed. A drag that starts in a part that scrolls, not at its top, scrolls it.
export function attachBubbleSwipe() {
  let d = null;
  document.addEventListener("touchstart", e => {
    const pop = e.target && e.target.closest && e.target.closest(".deppop, .qr-overlay-inner");   // a QR enlargement is a sheet too
    if (!pop || e.touches.length !== 1) { d = null; return; }
    // the sheet swipe's own guards (F13): a drag that starts in a field is the field's; one in a scroller that is not at its
    // top — the bubble itself included, which m.css makes the scroller — scrolls it
    if (e.target.closest("input, textarea, select")) { d = null; return; }
    let sc = e.target;
    for (; sc; sc = sc === pop ? null : sc.parentElement) if (sc.scrollHeight > sc.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(sc).overflowY)) break;
    if (sc && sc.scrollTop > 0) { d = null; return; }
    d = { pop, x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now(), dy: 0 };
  }, { passive: true, capture: true });
  // ⚠️ NOT PASSIVE: on a real phone the page under a bubble took the drag as its own scroll and Chrome sent touchcancel —
  // the bubble never closed (operator, 2026-10-29). A downward drag on it is the bubble's, so the page is told no.
  document.addEventListener("touchmove", e => {
    if (!d) return;
    const ddx = Math.abs(e.touches[0].clientX - d.x), ddy = e.touches[0].clientY - d.y;
    if (!d.dy && ddx > 10 && ddx > Math.abs(ddy)) { d.pop.style.removeProperty("transform"); d = null; return; }   // sideways: not a close
    d.dy = Math.max(0, ddy);
    if (d.dy > 0 && e.cancelable) e.preventDefault();
    // important: m.css docks a bubble with `transform: none !important`, which a plain inline transform loses to — the
    // bubble stood still under the finger (operator, 2026-10-29: "glitching")
    d.pop.style.setProperty("transition", "none", "important");
    if (d.dy) d.pop.style.setProperty("transform", "translateY(" + d.dy + "px)", "important"); else d.pop.style.removeProperty("transform");
  }, { passive: false, capture: true });
  const bubbleEnd = () => {
    if (!d) return;
    const { pop, dy, t } = d; d = null;
    const back = () => { pop.style.setProperty("transition", "transform .2s var(--ease)", "important"); pop.style.removeProperty("transform"); };
    if (dy < 70 && !(dy > 24 && dy / Math.max(1, Date.now() - t) > 0.5)) return back();
    if (pop.classList.contains("m-titletap")) return pop.remove();
    if (pop.classList.contains("qr-overlay-inner")) return pop.parentElement.click();   // its own close (crypto.js qrZoom)
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));   // a pinned one
    pop.dispatchEvent(new MouseEvent("mouseleave"));                                                          // one a tap opened as a hover
    setTimeout(() => { if (pop.isConnected) back(); }, 260);
  };
  document.addEventListener("touchend", bubbleEnd, { capture: true });
  document.addEventListener("touchcancel", bubbleEnd, { capture: true });
}

// A phone: a notification goes on a swipe in any direction (operator, 2026-10-29) — dragged more than 50 px it leaves that
// way and is gone; less, it springs back. Its own timer still ends it otherwise.
export function attachToastSwipe() {
  let d = null;
  document.addEventListener("touchstart", e => {
    const t = e.target && e.target.closest && e.target.closest(".toasts > .toast");
    d = t && e.touches.length === 1 ? { t, x: e.touches[0].clientX, y: e.touches[0].clientY, dx: 0, dy: 0 } : null;
  }, { passive: true, capture: true });
  document.addEventListener("touchmove", e => {
    if (!d) return;
    d.dx = e.touches[0].clientX - d.x; d.dy = e.touches[0].clientY - d.y;
    d.t.style.transition = "none"; d.t.style.transform = "translate(" + d.dx + "px," + d.dy + "px)";
    d.t.style.opacity = String(Math.max(0.2, 1 - Math.hypot(d.dx, d.dy) / 220));
  }, { passive: true, capture: true });
  document.addEventListener("touchend", () => {
    if (!d) return;
    const { t, dx, dy } = d; d = null;
    t.style.transition = "transform .2s var(--ease), opacity .2s var(--ease)";
    const n = Math.hypot(dx, dy);
    if (n < 50) { t.style.transform = ""; t.style.opacity = ""; return; }
    t.style.transform = "translate(" + (dx / n * 480) + "px," + (dy / n * 480) + "px)"; t.style.opacity = "0";
    setTimeout(() => t.remove(), 220);
  }, { capture: true });
}

// A phone: a sheet is docked at the bottom and as tall as what it holds, so a hint, a check or an error that comes and goes
// while someone types moved the whole sheet, the field with it, up and down (operator, 2026-10-29: "data entry must be
// smooth"). The first time a text field in a sheet takes the focus, the sheet takes its full height and keeps it until it
// closes: what changes below the field no longer moves it (m/m.css .sheet.m-typed).
const TEXT_FIELD = "textarea, input:not([type]), input[type=text], input[type=search], input[type=email], input[type=url], input[type=number], input[type=password], input[type=tel]";
export function attachTypingHold() {
  document.addEventListener("focusin", e => {
    const t = e.target, sh = t && t.closest && t.matches && t.matches(TEXT_FIELD) && !t.readOnly && t.closest(".overlay .sheet");
    if (sh) sh.classList.add("m-typed");
  }, true);
}

// A phone: while a list or a bubble is open (a dropdown, the user picker, a bottom bubble), a tap anywhere outside it only
// closes it and drops the keyboard — the tap does not also open what happened to be under the finger (operator,
// 2026-10-29: "tapping anywhere else must only close the list and focus out"). The layers close themselves on that
// pointerdown as they always did; this eats the click that follows.
export function attachOutsideTapGuard() {
  let eat = 0;
  document.addEventListener("pointerdown", e => {
    eat = 0;
    const layer = document.querySelector(".ddpop, .uc-pop, .deppop, .osdd-menu, .osapp-menu");   // the OS / app pickers (turn.js)
    const t = e.target, ae = document.activeElement;
    if (!layer || (t && layer.contains(t)) || (ae && ae !== document.body && ae.contains && ae.contains(t))) return;
    eat = Date.now();
    if (ae && ae.blur && ae.matches && ae.matches("input, textarea, select")) ae.blur();
    document.querySelectorAll(".deppop.m-titletap").forEach(b => b.remove());   // its own close rides the click eaten below
  }, true);
  document.addEventListener("click", e => {
    if (!e.isTrusted) return;                        // a click the app sends itself (a swipe's close) is never the eaten tap
    if (!eat || Date.now() - eat > 800) return;
    eat = 0; e.stopPropagation(); e.preventDefault();
    document.dispatchEvent(new CustomEvent("m-outside-tap"));   // a layer that closes on a document click closes on this instead (turn.js)
  }, true);
}

/* Every label table below is built ONCE, on first use — never at module load. T() only answers correctly
   after loadLang() has resolved, and these modules are imported before that; a table frozen at import time
   would be English forever. Caching for the process is safe because setLang() reloads the page. */
const once = build => { let v; return () => (v !== undefined ? v : (v = build())); };

// Display label overrides where the internal status key differs from the word shown. Two remaps, both
// display-only (keys stay put so persisted settings / filters / deep-links don't move):
//   disabled → "blocked"    — the access-revoke settled state (key mirrors the roster `disabled` flag)
//   blocked  → "restricted" — the DPI/no-handshake FAULT (freed the word "blocked" for the revoke state)
export const STATUS_LABEL = { disabled: "blocked", blocked: "restricted" };
/* The panel's status vocabulary — one table, because these words are the thing an operator reads on every
   badge, filter and column, and they have to mean the same everywhere. Keys carry a `status|` context: the
   same English word translates differently as a status than as a verb elsewhere ("Restoring" the noun-state
   vs "restoring" the running op below), and the context is stripped for the English fallback. */
const STATUS_WORDS = once(() => ({
  online: T("status|Online"), ready: T("status|Ready"), pending: T("status|Pending"), creating: T("status|Creating"),
  rotating: T("status|Rotating"), restoring: T("status|Restoring"), partial: T("status|Partial"),
  dangling: T("status|Dangling"), broken: T("status|Broken"), faulty: T("status|Faulty"),
  blocked: T("status|Blocked"), restricted: T("status|Restricted"), expired: T("status|Expired"),
  expiring: T("status|Expiring"), blocking: T("status|Blocking"), unknown: T("status|Unknown"),
  working: T("status|Server is being updated"),
  unassigned: T("status|Unassigned"), orphan: T("status|Orphan"), removing: T("status|Removing"), empty: T("status|Empty"),
}));
// badges show a capitalised label (Online / Dangling / Broken …); an unlisted status falls back to its key
export const statusLabel = s => { const k = STATUS_LABEL[s] || s || ""; return STATUS_WORDS()[k] || (k.charAt(0).toUpperCase() + k.slice(1)); };

// ── deferred navigation intent: "open Settings, on THIS section" ────────────────────────────────
// The target screen may not be mounted yet (a fresh navigation) or may already be (a modal asking to jump
// there), so both paths exist: a pending value the screen picks up on mount, and a setter the mounted
// screen registers. It lives here rather than in the router because opening Settings from inside a modal
// has to close the modal stack first, and that stack is this module's.
let _pendingSection = null, _pendingTurnIps = false, _pendingLocal = false, _setSection = () => {};
export function goSettings(section) { _pendingSection = section; closeAllModals(); go("#/panel/settings"); }
export function goSettingsTurnIps() { _pendingSection = "turn"; _pendingTurnIps = true; closeAllModals(); go("#/panel/settings"); }
export function goSettingsLocalIp() { _pendingSection = "access"; _pendingLocal = true; closeAllModals(); go("#/panel/settings"); }   // …with 127.0.0.1 in "Listen IP", not saved
export const takePendingLocal = () => { const v = _pendingLocal; _pendingLocal = false; return v; };
export const setPendingSection = s => { _pendingSection = s; };
export const takePendingSection = () => { const s = _pendingSection; _pendingSection = null; return s; };
export const takePendingTurnIps = () => { const v = _pendingTurnIps; _pendingTurnIps = false; return v; };
export const registerSectionSetter = fn => { _setSection = fn || (() => {}); };
export const gotoSettingsSection = s => _setSection(s);

// The generic inline tag chip — every dense row signature is built from these. `color` tints via --tgc.
// `gen3`: an AWG tag of an AmneziaWG 3.1 interface — the 3.1 colour and its tooltip (docs/AWG3-PLAN.md D-colour); `notip` for a
// tag that is itself a hover bubble's trigger, where a native tooltip would sit on top of the bubble.
export function Tag({ kind, label, color, muted, gen3, notip }) {
  return html`<span class=${"tg tg-" + (kind || "gen") + (gen3 ? " awg3" : "") + (muted ? " muted" : "")} style=${color && !muted ? "--tgc:" + color : ""} ...${notip ? {} : tip3(gen3)}>${label}</span>`;
}
// Is this roster target an AWG deployment on an AmneziaWG 3.1 interface? What every protocol tag of a target passes as `gen3`.
export const tgt3 = t => !!t && awgGen(t.node, t.iface) === "3.1";
// A generation switch the node has not applied yet (model.js awgGenPending) — from the moment the operator confirms it until the
// node reports the new version, however long that is: new QR codes already carry the new config, and until the node switches they
// do not connect. Nothing for an interface with no switch in flight, which is every interface of a 2.0 fleet. `short` on the interface
// card, where the version is already said by the badge's colour and a long tag squeezes the name.
export function awgSwitchTag(node, iface, short) {
  const to = awgGenPending(node, iface);
  if (!to) return null;
  return html`<span class="tg tg-pending" title=${nodeStale(node)
      ? T("{v1} is not reporting — the switch applies when it is back. Until then its clients keep working on the old config, and new QR codes already show the new one.", { v1: Store.nodeName(node) })
      : T("Waiting for the node to apply it — until then its clients keep working on the old config, and new QR codes already show the new one.")}><${Ic} i="clock"/>${short ? T("tag|switching") : to === "3.1" ? T("tag|switching to 3.1") : T("tag|switching to 2.0")}</span>`;
}

// ───────────────────────── sheets, section furniture, confirms ─────────────────────────
// The recurring section header: <h2>title</h2> + an optional .count pill + a right-hand spacer.
// title/count may be a string or html; count null → no pill; grow===false → no spacer. The few
// headers with a styled/classed h2 or extra children (the Live .tags) stay inline.
/* `anchor` is a STABLE identity for the section, independent of the words in its heading. The Overview rail
   jumps between sections and scroll-spies them; it used to find them by matching the <h2> text, which is
   exactly the coupling that breaks the moment the heading is translated — silently, since a nav button that
   finds nothing simply does nothing. Anything that needs to locate a section must key off data-sec. */
export function secTitle(title, count, grow, anchor) {
  return html`<div class="section-title" data-sec=${anchor || null}><h2>${title}</h2>${count != null ? html`<span class="count">${count}</span>` : null}${grow === false ? null : html`<span class="grow"></span>`}</div>`;
}

// The shared toolbar search box (Peers / Users / Activity / Live / expanded-peer grids): a magnifier
// icon + a filter input. Only placeholder / value / onInput vary per screen.
export function SearchBox({ placeholder, value, onInput }) {
  return html`<div class="search"><${Ic} i="search"/><input placeholder=${placeholder} value=${value} onInput=${onInput}/></div>`;
}

// The standard modal footer action row: [optional `left` buttons] · spacer · Cancel · one primary/danger action.
// Collapses the ~15 dialogs that share this exact shape into one call; irregular footers (multiple actions,
// a left-aligned Cancel) stay inline. `danger` paints the action red; `actionCls` overrides the class outright;
// `title`/`disabled` are only emitted when passed, so the rendered DOM stays byte-identical to the old inline form.
// `btn-dismiss` marks the footer's Close / Cancel / Back — the same `btn-ghost` as QR or Targets, so CSS could not find it — for
// the phone's footer rule (m/m.css: the dismiss and the main action share the bottom line). It styles nothing on a desktop.
export function footRow({ left, cancelLabel, onCancel, action, onAction, danger, actionCls, disabled, title }) {
  return html`<${Fragment}>${left || null}<span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${onCancel}>${cancelLabel || T("Cancel")}</button>${action != null ? html`<button class=${actionCls || ("btn " + (danger ? "btn-danger" : "btn-primary"))} disabled=${disabled} ...${title != null ? { title } : {}} onClick=${onAction}>${action}</button>` : null}<//>`;
}
// subject = {kind:"peer"|"user", id} — when that peer/user is blocked, the whole modal takes the red "blocked"
// treatment (border + header tint + a BLOCKED chip). Looked up live (useStore) so it reacts to block/unblock
// done from within the modal, on every modal that carries a subject (QR / view / edit / targets / turn).
export function subjectBlocked(subject) {
  if (!subject || !subject.id) return false;
  const rec = subject.kind === "user" ? Store.user(subject.id) : Store.peer(subject.id);
  return !!(rec && rec.disabled);
}
// Swipe down to close, on a phone (docs/MOBILE-PLAN.md hook 2; sub.js attachSwipeClose's gesture, downward only). Only the
// TOPMOST sheet takes it — by construction: the listeners are on the sheet itself and a child's overlay covers its parent. It yields to an inner scroller that can still scroll up, a sideways move is never a close, and a touch
// that starts on a field never closes (selecting text in a config). A committed swipe goes through the sheet's own tryClose, so
// a dirty sheet shows its "Discard?" and springs back, and a sheet with onBack goes Back. `noSwipe`: a sheet holding a secret
// shown once (a node token, the encryption key, a router config) ignores it, since tryClose closes a CLEAN sheet without asking.
function attachSheetSwipe(root, canSwipe, wantsGuard, close) {
  let st = null;
  const scrollerAbove = el => {        // an element between the touch and the sheet that can still scroll content down
    for (; el && el !== root; el = el.parentElement) {
      if (el.scrollTop > 0 && el.scrollHeight > el.clientHeight) { const o = getComputedStyle(el).overflowY; if (o === "auto" || o === "scroll") return true; }
    }
    return false;
  };
  const reset = spring => {
    root.classList.remove("m-dragging");
    if (spring) { root.classList.add("m-springback"); setTimeout(() => root.classList.remove("m-springback"), 240); }
    root.style.transform = "";
  };
  const onStart = e => {
    st = null;
    if (e.touches.length !== 1 || !canSwipe()) return;
    const t = e.target;
    if (t && t.closest && t.closest("input, textarea, select, [contenteditable], .ddpop")) return;
    if (scrollerAbove(t)) return;
    st = { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now(), dy: 0, on: false };
  };
  const onMove = e => {
    if (!st) return;
    const dx = e.touches[0].clientX - st.x, dy = e.touches[0].clientY - st.y;
    if (!st.on) {
      if (Math.abs(dx) > 10 && Math.abs(dx) > Math.abs(dy)) { st = null; return; }   // sideways: a rail, a pager — never a close
      if (dy < -6) { st = null; return; }                                              // up: the content scrolls
      if (dy < 10) return;
      st.on = true; root.classList.add("m-dragging");
    }
    e.preventDefault();
    st.dy = Math.max(0, dy);
    root.style.transform = "translateY(" + st.dy + "px)";
  };
  const onEnd = () => {
    if (!st) return;
    const s = st; st = null;
    if (!s.on) return;
    const fast = s.dy > 40 && s.dy / Math.max(1, Date.now() - s.t) > 0.6;
    if (!(s.dy > Math.min(140, root.offsetHeight * 0.3) || fast)) return reset(true);
    if (wantsGuard()) { reset(true); close(); return; }              // the discard prompt shows: spring back, never off the screen
    root.classList.remove("m-dragging"); root.classList.add("m-springback");
    root.style.transform = "translateY(100%)";
    setTimeout(() => { close(); if (root.isConnected) reset(false); root.classList.remove("m-springback"); }, 180);
  };
  root.addEventListener("touchstart", onStart, { passive: true });
  root.addEventListener("touchmove", onMove, { passive: false });
  root.addEventListener("touchend", onEnd);
  const onCancel = () => { if (st && st.on) reset(true); st = null; };
  root.addEventListener("touchcancel", onCancel);
  return () => { root.removeEventListener("touchstart", onStart); root.removeEventListener("touchmove", onMove); root.removeEventListener("touchend", onEnd);
    root.removeEventListener("touchcancel", onCancel); };   // all four (F43)
}
// `step`: a screen inside the sheet (group-sheet.js) — a phone's Back leaves it first; the X, Esc and the swipe still close the sheet.
export function Sheet({ title, children, foot, onClose, width, headExtra, dirtyRef, closeRef, cleanRef, onBack, noGuard, noSwipe, subject, err, step }) {
  useStore();                                    // track live block/unblock while the modal is open
  onClose = onClose || closeModal;
  const blocked = subjectBlocked(subject);
  const ref = useRef(null);
  const dirty = useRef(false);   // set by a real user edit — programmatic value changes don't fire input/change
  const discardRef = useRef(false);             // armed once; read live so the captured onKey closure stays correct
  const [discard, setDiscardState] = useState(false);
  const setDiscarding = v => { discardRef.current = v; setDiscardState(v); };
  const fields = () => Array.from(ref.current ? ref.current.querySelectorAll("input,textarea,select") : []);
  // closing a dirty sheet swaps the footer into an inline "discard?" confirm instead of a native dialog. `dirtyRef`
  // lets a caller flag changes the input/change listener can't see (e.g. click-toggled grids). `noGuard` opts out
  // entirely — view modals (QR / turn configs) save every field inline, so there's nothing to discard.
  const wantsGuard = () => !noGuard && (dirty.current || (dirtyRef && dirtyRef.current)) && !discardRef.current;
  const tryClose = () => { if (wantsGuard()) { setDiscarding(true); return; } onClose(); };
  if (closeRef) closeRef.current = tryClose;   // expose the guarded close so a footer Cancel routes through it too
  // ⚠️ A SHEET THAT SAVES ITSELF NEEDS A WAY TO SAY SO. `dirty` is set by any input/change event and was
  // never cleared, so a sheet whose own body writes to the server (rather than closing through the footer
  // action) went on guarding forever: save everything, click outside, and it asks whether to discard
  // changes that are already on disk — which teaches the operator to click through the one dialog that
  // matters. `cleanRef` is the caller saying "committed"; the input listener arms it again on the next edit.
  if (cleanRef) cleanRef.current = () => { dirty.current = false; };
  // The keydown listener below is registered ONCE (useEffect []), but openModal REPLACES one <Sheet> with
  // another at the same position, so Preact reuses this instance and only updates props — the effect never
  // re-runs. Without this ref, Esc would keep calling the FIRST render's onClose: a config sheet reached via a
  // `back` (turn configs → back to QR) closed everything on Esc while ✕/backdrop/Back (recreated each render)
  // correctly went back. Route Esc through the live tryClose instead.
  const tryCloseRef = useRef(tryClose); tryCloseRef.current = tryClose;
  const stepRef = useRef(step); stepRef.current = step;
  const noGuardRef = useRef(noGuard); noGuardRef.current = noGuard;   // read live (the Sheet instance is reused across openModal)
  const noSwipeRef = useRef(noSwipe); noSwipeRef.current = noSwipe;
  const wantsGuardRef = useRef(wantsGuard); wantsGuardRef.current = wantsGuard;

  useEffect(() => {
    const root = ref.current; if (!root) return;
    // [data-nodirty]: a control that only chooses what the sheet SHOWS (a traffic window's dates, the vault's unlock) — nothing to
    // save, nothing to lose, and its Enter is its own (below)
    // [data-tracked]: a field whose change the caller's `dirtyRef` already tracks EXACTLY (against what the sheet opened on), so
    // its own input does not arm the guard — an edit undone there asks nothing (limits-l5 F14: the guard OR'd a typed flag that
    // never cleared). Only on a field the caller's dirtyRef covers: anything left unmarked is guarded as before.
    const onEdit = e => { if (!(e.target && e.target.closest && e.target.closest("[data-nodirty],[data-tracked]"))) dirty.current = true; };
    root.addEventListener("input", onEdit, true);
    root.addEventListener("change", onEdit, true);
    // fields can opt out of autofocus with [data-noautofocus] (e.g. the VK box); and a view modal (noGuard)
    // never grabs focus onto a button as a fallback
    let first = root.querySelector("[autofocus]") || root.querySelector("input:not([data-noautofocus]),textarea:not([data-noautofocus]),select,button.btn-primary");
    if (first && noGuardRef.current && first.tagName === "BUTTON") first = null;
    // A phone never focuses a field by itself (operator, 2026-10-29): that raises the on-screen keyboard over a sheet the
    // operator opened to read. The field is one tap away.
    if (first && !isMobile()) setTimeout(() => { try { first.focus(); } catch (_) {} }, 0);
    const tok = { close: () => (stepRef.current ? stepRef.current() : tryCloseRef.current()) }; _sheetStack.push(tok);   // only the TOP stacked Sheet reacts to Esc/Enter/Tab; a phone's Back closes it through `close`
    const onKey = e => {
      if (_qrZoomOpen()) return;   // a QR enlargement is open — let it handle Esc (collapse it, keep the modal)
      if (_sheetStack[_sheetStack.length - 1] !== tok) return;   // a child modal is on top — defer to it
      if ((e.key === "Enter" || e.key === "Escape") && e.target && e.target.dataset && e.target.dataset.enter === "self") return;   // input handles its own Enter/Esc (e.g. inline rename) — don't submit/close the sheet
      // ⚠️ AN OPEN DROPDOWN OWNS ENTER AND ESCAPE, and this listener is on `document` in the CAPTURE phase —
      // so without this it beats the popup's own handler every time. MEASURED: with a list open in a sheet,
      // Enter on a row fired the sheet's primary button. The operator was choosing an option and the form
      // submitted instead, which on the interface sheet means creating the interface. The popup is portalled
      // to <body>, so it is not inside `root` and no focus- or containment-based test can see it; its class
      // is the signal, exactly as `_qrZoomOpen()` above is for an enlarged QR.
      if ((e.key === "Enter" || e.key === "Escape") && document.querySelector(".ddpop")) return;
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); tryCloseRef.current(); return; }
      // A focused button, link or switch IN THIS SHEET owns its Enter — the browser clicks IT. Taken for the sheet's primary,
      // Enter on Cancel or Remove saved or created instead (s9b F10). Its pickers' layers count as the sheet (portalled to
      // <body>, as `.ddpop` above). One behind the overlay (the phone keeps focus on the button that opened the sheet) is
      // not the sheet's: its Enter stays the primary's, never a click behind the modal. A [data-nodirty] control owns its Enter
      // the same way: it is no part of what Save saves, and Enter in the vault's password saved the edit waiting on Edit peer,
      // wrong password or right.
      if (e.key === "Enter" && e.target.closest && (root.contains(e.target) || e.target.closest(".uc-pop, .deppop, .osdd-menu, .osapp-menu, .catpick-pop"))
          && e.target.closest("button, a[href], [role=button], [role=switch], [role=radio], [role=checkbox], [role=tab], [data-nodirty]")) return;
      // A held Enter is one press: its repeats never reach the primary — on a phone the Enter that opened a confirmation
      // would otherwise, held a moment, confirm it unseen (verify F12). A textarea's repeated newlines stay its own.
      if (e.key === "Enter" && e.repeat && e.target.tagName !== "TEXTAREA") { e.preventDefault(); return; }
      if (e.key === "Enter" && !noGuardRef.current && e.target.tagName !== "TEXTAREA" && !e.shiftKey) {
        // view modals (QR / turn) have no single submit action — Enter must not fire a random primary button
        // (e.g. "Enable subscription"); their own fields (the VK box) handle Enter themselves
        const primary = root.querySelector(".sheet-foot .btn-primary:not([disabled])") || root.querySelector(".btn-primary:not([disabled])");
        if (primary) { e.preventDefault(); primary.click(); }
        return;
      }
      if (e.key === "Tab") {                                   // focus trap
        const f = Array.from(root.querySelectorAll("input,textarea,select,button")).filter(el => !el.disabled && el.offsetParent !== null);   // as they stand on the page
        if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    document.addEventListener("keydown", onKey, true);          // capture so it works regardless of focus
    const unswipe = isMobile() ? attachSheetSwipe(root, () => !noSwipeRef.current, () => wantsGuardRef.current(), () => tryCloseRef.current()) : null;
    return () => {
      if (unswipe) unswipe();
      document.removeEventListener("keydown", onKey, true);
      _sheetStack = _sheetStack.filter(t => t !== tok);
      root.removeEventListener("input", onEdit, true);
      root.removeEventListener("change", onEdit, true);
    };
  }, []);

  return html`<div class="overlay show" onClick=${e => { if (e.target.classList.contains("overlay")) tryClose(); }}>
    <div class=${"sheet" + (blocked ? " blocked" : "")} role="dialog" aria-modal="true" ref=${ref} style=${width ? "width:" + width + "px;max-width:calc(100vw - 32px)" : ""}>
      <div class="sheet-head"><h3>${title}</h3>${blocked ? html`<span class="blocked-tag"><${Ic} i="off"/> ${T("status|Blocked")}</span>` : null}${headExtra || null}${onBack
        ? html`<button class="sheet-back" onClick=${tryClose}><${Ic} i="back"/> ${T("Back")}</button>`
        : html`<button class="x" onClick=${tryClose}>×</button>`}</div>
      <div class="sheet-body">${children}${err ? html`<div class="formmsg err" role="alert">${err}</div>` : null}</div>
      ${(foot || discard) ? html`<div class="sheet-foot">${discard
        ? html`<${Fragment}><span class="discard-msg"><${Ic} i="warn"/> ${T("Discard unsaved changes?")}</span><span class="grow"></span>
            <button class="btn btn-ghost btn-dismiss" onClick=${() => setDiscarding(false)}>${T("Keep editing")}</button>
            <button class="btn btn-danger" onClick=${onClose}>${T("Discard")}</button></>`
        : foot}</div>` : null}
    </div></div>`;
}

// Designed confirmation modal — the in-app replacement for native confirm(). `danger` paints the
// action button red; `danger`/`warn` give the notice a warn tint + icon (else a neutral info note).
// `back` (optional) = where Cancel / Esc returns to (e.g. reopen the peer view it was launched from);
// default just closes. After a confirmed action we always close, since the action changed the state.
// Error/log bodies (captured installer output, command errors) carry ANSI colour codes + newlines that read
// as one mashed line. `log:` renders them line-by-line, ANSI stripped for humans ("rendered"), with a toggle
// to the unprocessed log ("raw", ESC shown as ␛, still line-by-line). Used by every error/detail modal.
export function logRendered(s) { return String(s == null ? "" : s).replace(/\x1b\[[0-9;?]*[ -\/]*[@-~]/g, "").replace(/\r/g, "").replace(/[ \t]+$/gm, ""); }
export function logRaw(s) { return String(s == null ? "" : s).replace(/\x1b/g, "␛").replace(/\r/g, ""); }
export function LogBody({ text, raw }) {
  const t = (raw ? logRaw(text) : logRendered(text)).replace(/\n+$/, "");
  return html`<div class=${"logview" + (raw ? " raw" : "")}>${t.split("\n").map(l => html`<div class="logline">${l === "" ? " " : l}</div>`)}</div>`;
}
// Opened from within a modal → stack it as a child (parent stays mounted; ✕/Esc/Cancel pop back). Opened
// standalone (from a table/card) → open as the root. This is the one rule: a modal opened from a modal is
// a child. `openChildOrRoot` captures it for every opener that can be reached both ways.
export function openChildOrRoot(node) { (_stack.length ? pushModal : openModal)(node); }
export function openConfirm(opts) { openChildOrRoot(html`<${ConfirmSheet} ...${opts}/>`); }

/* "Confirm by typing <b>NAME</b>" — a placeholder that has to be BOLD, so it cannot be one text node. It is
   still ONE translatable sentence: split the translation on its own {name} marker and render the parts around
   the bold word. That keeps each language's word order (Russian puts the name last) without concatenating. */
function typePrompt(word) {
  const [before, after] = Tsplit("Confirm by typing {name}", "name");
  return html`<${Fragment}>${before}<${ConfirmPhrase} phrase=${word} bold=${true}/>${after}<//>`;
}
export function ConfirmSheet({ title, body, note, log, confirmLabel, busyLabel, cancelLabel, danger, warn, onConfirm, back, requireType }) {
  back = back || closeModal;
  const [busy, setBusy] = useState(false);
  const [raw, setRaw] = useState(false);
  const [typed, setTyped] = useState("");
  const isLog = log != null && String(log) !== "";
  const canToggle = isLog && logRaw(log) !== logRendered(log);   // only offer raw/rendered when they differ (ANSI present)
  const typeOk = !requireType || typed.trim() === requireType;   // type-to-confirm gate for destructive actions
  const go = async () => { if (busy || !typeOk) return; if (!onConfirm) return back(); setBusy(true); const seq = _modalSeq;
    try { await onConfirm(); } finally { if (_modalSeq === seq) closeModal(); else setTimeout(() => setBusy(false), 500); } };
  // onConfirm opened another modal: nothing to close (no flicker) — but this sheet may BE that modal (closed and pushed again in one
  // step, Preact keeps the instance) or wait under it, so its button works again. Half a second later: the second click of a double
  // click lands on the same place, and must not answer a question nobody has read
  const tone = danger || warn;
  return html`<${Sheet} title=${title} onClose=${back}
    foot=${html`<${Fragment}>
      ${canToggle ? html`<button class="btn btn-ghost logtoggle" onClick=${() => setRaw(r => !r)}>${raw ? T("Display rendered") : T("Display raw")}</button>` : null}
      <span class="grow"></span>
      <button class=${"btn " + (onConfirm ? "btn-ghost btn-dismiss" : "btn-primary")} onClick=${back}>${onConfirm ? (cancelLabel || T("Cancel")) : (confirmLabel || T("Close"))}</button>
      ${onConfirm ? html`<button class=${"btn " + (danger ? "btn-danger" : "btn-primary")} disabled=${busy || !typeOk} onClick=${go}>${busy ? html`<span class="spin sm"></span>${busyLabel || T("Working…")}` : (confirmLabel || T("Confirm"))}</button>` : null}</>`}>
    ${isLog
      ? html`<${LogBody} text=${log} raw=${raw}/>`
      : html`<${Fragment}>
          <div class=${"notice" + (tone ? " warn" : "")}><${Ic} i=${tone ? "warn" : "info"}/><span>${body}</span></div>
          ${note || null}
          ${requireType ? html`<label class="confirm-type"><span>${typePrompt(requireType)}</span>
            <input class="ctype-input" type="text" autofocus spellcheck="false" autocomplete="off" placeholder=${requireType} value=${typed}
              onInput=${e => setTyped(e.target.value)} onKeyDown=${e => { if (e.key === "Enter") go(); }}/></label>` : null}
        <//>`}
  <//>`;
}

// A QR enlargement (see qrZoom) is a plain DOM overlay outside the Preact tree, and while one is open Esc
// must collapse IT rather than close the sheet underneath. That overlay lives in the config/QR layer, above
// this module, so the sheet asks through an injected probe instead of importing upward.
let _qrZoomOpen = () => false;
export const setQrZoomProbe = fn => { _qrZoomOpen = fn; };

// App registers how a modal stack actually renders (see the header note).
// It registers in an effect, after the first paint: a sheet somebody opened in between is drawn now, not lost.
export const setModalRenderer = fn => { _setStack = fn; if (_stack.length) fn(_stack); };
// How deep the modal stack is. Openers ask this to decide "replace the top" vs "stack a child", and the
// service-issue alert uses it to avoid popping over a modal the operator already has open.
export const modalDepth = () => _stack.length;
// Drop every modal WITHOUT the focus-blur closeModal does. The hash router calls this on navigation: the
// screen underneath is being replaced anyway, and blurring there would fight the new screen's autofocus.
export const clearModalStack = () => _applyStack([]);
export const blurActive = () => _blurActive();

// ───────────────────────── drag-to-reorder ─────────────────────────
// Order `items` by their position in `savedOrder` (a list of ids); ids not in the saved order keep
// their original relative order and go LAST (so a newly-reported iface/turn appears at the end).
export function orderById(items, savedOrder, idOf) {
  const ord = savedOrder || [];
  if (!ord.length) return items;
  const pos = new Map(ord.map((id, i) => [id, i]));
  return items.map((it, i) => [it, i]).sort((a, b) => {
    const pa = pos.has(idOf(a[0])) ? pos.get(idOf(a[0])) : Infinity;
    const pb = pos.has(idOf(b[0])) ? pos.get(idOf(b[0])) : Infinity;
    return pa - pb || a[1] - b[1];
  }).map(x => x[0]);
}
// 6-dot grip glyph used as the drag handle on reorderable cards.
export const GRIP_SVG = `<svg width="11" height="16" viewBox="0 0 11 16" fill="currentColor"><circle cx="3" cy="3" r="1.4"/><circle cx="8" cy="3" r="1.4"/><circle cx="3" cy="8" r="1.4"/><circle cx="8" cy="8" r="1.4"/><circle cx="3" cy="13" r="1.4"/><circle cx="8" cy="13" r="1.4"/></svg>`;
// HTML5 drag-reorder. `ids` is the CURRENT visible order; `onReorder(newIds)` persists it. Returns
// per-item props: grip(id) for the handle, zone(id) for the card wrapper, plus the live dragId.
// FLIP: after a reorder re-renders the (keyed) cards into new positions, slide each from where it WAS
// (`first` rects, snapshot at drop time) to where it now is, so it's visible what moved and where.
export function flipPlay(container, first) {
  requestAnimationFrame(() => {
    const moved = [];
    for (const el of container.querySelectorAll("[data-rid]")) {
      const f = first.get(el.dataset.rid); if (!f) continue;
      const l = el.getBoundingClientRect();
      const dx = f.left - l.left, dy = f.top - l.top;
      if (dx || dy) { el.style.transition = "none"; el.style.transform = "translate(" + dx + "px," + dy + "px)"; moved.push(el); }   // INVERT
    }
    if (!moved.length) return;
    requestAnimationFrame(() => { for (const el of moved) { el.style.transition = "transform .24s cubic-bezier(.2,.7,.2,1)"; el.style.transform = ""; } });   // PLAY
    setTimeout(() => { for (const el of moved) { el.style.transition = ""; el.style.transform = ""; } }, 320);
  });
}
export function useReorder(ids, onReorder, axis = "x", sel = {}) {   // axis "x" = horizontal grid (left/right edges); "y" = vertical list (top/bottom); sel = {container, card} CSS selectors
  const CONT_SEL = sel.container || ".ifgrid, .nodegrid";   // the drop container (dragEnd has no event target for it)
  const CARD_SEL = sel.card || ".ifcard, .ncard";           // the draggable row/card (for the floating ghost + FLIP)
  const [drag, setDrag] = useState(null);     // { id, k } — for the highlight (k = insertion index among the OTHER cards)
  const dragId = drag && drag.id;
  const prev = useRef(null);      // our floating translucent preview
  const box = useRef(null);       // the preview's box: a bare copy of the container (see onDragStart)
  const off = useRef([0, 0]);     // cursor offset within the grabbed card
  const cont = useRef(null);      // container element (dragEnd has no event target for it)
  const liveK = useRef(-1);       // CURRENT insertion index — a ref so dragEnd never reads a stale closure
  const idRef = useRef(null);     // the dragged id
  const esc = useRef(false);      // ESC pressed mid-drag → cancel (best-effort; some browsers swallow keydown while dragging)
  const onKey = useRef(null);
  const rest = dragId ? ids.filter(x => x !== dragId) : ids;
  const k = drag ? drag.k : -1;
  const gapL = (k > 0 && k <= rest.length) ? rest[k - 1] : null;
  const gapR = (k >= 0 && k < rest.length) ? rest[k] : null;
  const trail = axis === "y" ? " drop-b" : " drop-r";
  const lead = axis === "y" ? " drop-t" : " drop-l";
  // insertion index from the cursor over the WHOLE container (releasing in a gap / past the ends still
  // lands at the nearest spot, no pixel-precise aiming). Counts the non-dragged cards before the cursor.
  const indexAt = (container, x, y) => {
    let i = 0;
    for (const el of container.querySelectorAll("[data-rid]")) {
      if (el.dataset.rid === dragId) continue;
      const r = el.getBoundingClientRect();
      if (axis === "y") { if (y > r.top + r.height / 2) i++; }
      else if (r.bottom < y) i++;
      else if (y >= r.top && (r.left + r.width / 2) < x) i++;
    }
    return i;
  };
  const movePrev = (x, y) => { if (prev.current) prev.current.style.transform = "translate(" + (x - off.current[0]) + "px," + (y - off.current[1]) + "px)"; };
  const stopPreview = () => { if (box.current) { box.current.remove(); box.current = null; } prev.current = null; };
  // Commit on dragEND (always fires) using the LAST highlighted position, so releasing OUTSIDE the
  // container still drops at the highlighted gap. ESC, or never highlighting a spot, returns to origin.
  const finish = () => {
    if (onKey.current) { window.removeEventListener("keydown", onKey.current, true); onKey.current = null; }
    const c = cont.current, kk = liveK.current, did = idRef.current, cancelled = esc.current;
    stopPreview(); cont.current = null; idRef.current = null; liveK.current = -1; esc.current = false;
    setDrag(null);
    if (cancelled || kk < 0 || !c || !did) return;            // ESC / nothing highlighted → back to original
    const first = new Map();                                   // FLIP: snapshot positions before the reorder
    for (const el of c.querySelectorAll("[data-rid]")) first.set(el.dataset.rid, el.getBoundingClientRect());
    const arr = ids.filter(x => x !== did); arr.splice(kk, 0, did);
    if (arr.join(" ") !== ids.join(" ")) { onReorder(arr); flipPlay(c, first); }
  };
  return {
    dragId,
    grip(id) {
      return {
        draggable: true,
        onDragStart: e => {
          cont.current = e.currentTarget.closest(CONT_SEL);
          idRef.current = id; liveK.current = -1; esc.current = false;
          onKey.current = ev => { if (ev.key === "Escape") esc.current = true; };
          window.addEventListener("keydown", onKey.current, true);
          const card = e.currentTarget.closest(CARD_SEL);
          try {
            e.dataTransfer.effectAllowed = "move";
            e.dataTransfer.setData("text/plain", id);
            const empty = new Image(); empty.src = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";
            e.dataTransfer.setDragImage(empty, 0, 0);
            if (card) {
              const r = card.getBoundingClientRect();
              off.current = [e.clientX - r.left, e.clientY - r.top];
              const g = card.cloneNode(true);
              g.classList.add("drag-ghost");
              g.style.cssText = "position:fixed;left:0;top:0;margin:0;width:" + r.width + "px;height:" + r.height + "px;pointer-events:none;z-index:9999;transform:translate(" + r.left + "px," + r.top + "px)";
              // the ghost stands in a bare copy of its container, as wide as the container's inside, so a card laid out by a
              // container query keeps that layout while dragged (the node grid's narrow card, 16g review F3: straight under
              // <body> the ghost fell back to the one-line grid and lost its gear and delete). Outside the container, so the
              // drop index never counts it
              const c = cont.current, b = c ? c.cloneNode(false) : document.createElement("div");
              const cs = c && getComputedStyle(c);
              b.removeAttribute("id");
              b.style.cssText = "position:fixed;left:0;top:0;margin:0;padding:0;border:0;height:0;overflow:visible;pointer-events:none;z-index:9999"
                + (c ? ";width:" + (c.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)) + "px" : "");
              b.appendChild(g);
              document.body.appendChild(b);
              prev.current = g; box.current = b;
            }
          } catch (_) {}
          setDrag({ id, k: -1 });
        },
        onDrag: e => { if (e.clientX || e.clientY) movePrev(e.clientX, e.clientY); },   // follow the cursor (fires even outside the container)
        onDragEnd: () => finish(),
      };
    },
    container() {
      return {
        onDragOver: e => { if (!dragId) return; e.preventDefault(); try { e.dataTransfer.dropEffect = "move"; } catch (_) {}
          movePrev(e.clientX, e.clientY);
          const nk = indexAt(e.currentTarget, e.clientX, e.clientY);
          liveK.current = nk;
          if (!drag || drag.k !== nk) setDrag({ id: dragId, k: nk }); },
        onDrop: e => { e.preventDefault(); },   // the real commit happens in dragEnd (covers release-outside too)
      };
    },
    item(id) {
      return { rid: id, cls: (dragId === id ? " dragging" : "") + (id === gapL ? trail : "") + (id === gapR ? lead : "") };
    },
  };
}

// ───────────────────────── shared bits ─────────────────────────
// Interface op lifecycle labels, one per verb \u00d7 phase. Accessors rather than tables so the words are
// looked up after the catalog loads (see `once` above); the verb itself is the fallback.
const IFOP_BUSY_W = once(() => ({ start: T("ifop|starting"), stop: T("ifop|stopping"), restart: T("ifop|restarting"), apply: T("ifop|applying"), ignore: T("ifop|ignoring"), unignore: T("ifop|restoring") }));
const IFOP_DONE_W = once(() => ({ start: T("ifop|started"), stop: T("ifop|stopped"), restart: T("ifop|restarted"), apply: T("ifop|applied"), ignore: T("ifop|ignored"), unignore: T("ifop|restored") }));
const IFOP_FAIL_W = once(() => ({ start: T("ifop|failed to start"), stop: T("ifop|failed to stop"), restart: T("ifop|failed to restart"), apply: T("ifop|failed to apply"), ignore: T("ifop|couldn\u2019t ignore"), unignore: T("ifop|couldn\u2019t restore") }));
export const ifopBusy = verb => IFOP_BUSY_W()[verb] || verb;
export const ifopDone = verb => IFOP_DONE_W()[verb] || verb;
export const ifopFail = verb => IFOP_FAIL_W()[verb] || T("ifop|failed");
// Verbs that resolve entirely IN THE PANEL (no node round-trip). trackIfaceOps judges an op by watching the
// interface come up or go down on the node, and its final `else` branch would grab these too and call them
// failed for never changing a datapath they never touch. Their click handler owns the whole lifecycle.
export const IFOP_PANEL = new Set(["ignore", "unignore"]);
// The optimistic op badge for an interface/WDTT card (busy→ok→fail flash, driven by trackIfaceOps). Returns the
// tag vnode or null so a card can show a live "applying/applied/failed" status like every other card.
export function opTag(key) {
  const op = Store.ifaceOp[key]; if (!op) return null;
  if (op.phase === "busy") return html`<span class="tg tg-busy"><${Ic} i="clock"/>${ifopBusy(op.verb)}</span>`;
  if (op.phase === "ok") return html`<span class="tg tg-ready"><${Ic} i="check"/>${ifopDone(op.verb)}</span>`;
  if (op.phase === "fail") return html`<${StatusTag} cls="tg-busy del" icon="warn" label=${ifopFail(op.verb)} msg=${op.err || T("the change failed on the node")} title=${T("Save failed on the node")}/>`;
  return null;
}
export const STATUS_RANK = { disabled: -1, expired: -1, blocking: -1, dangling: 0, broken: 0, blocked: 1, faulty: 1, partial: 1, pending: 2, creating: 2, rotating: 2, restoring: 2, expiring: 4, unknown: 3, working: 3, unassigned: 4, online: 5, ready: 6 };
export const STATUS_ICON = { online: "check", ready: "clock", partial: "warn", pending: "clock", creating: "clock", rotating: "refresh",
  blocked: "warn", faulty: "warn", dangling: "err", broken: "warn", unknown: "info", working: "clock", unassigned: "user", orphan: "link", removing: "trash", empty: "info",
  disabled: "off", blocking: "off", restoring: "refresh", expired: "warn", expiring: "warn" };

// a node/panel host that's mid re-install or method conversion (signalled before it goes down)
const PROC_LABEL = once(() => ({
  reinstalling: T("re-installing"), "converting-bare": T("converting to bare-metal"), "converting-docker": T("converting to docker"), updating: T("updating"), uninstalling: T("uninstalling"),
  reinstalled: T("re-installed"), "reinstalled-updated": T("re-installed and updated"), "converted-bare": T("converted to bare-metal"), "converted-docker": T("converted to docker"), updated: T("updated"), uptodate: T("up to date"),
  "reinstall-aborted": T("re-install aborted"), "convert-aborted": T("convert aborted"), "update-aborted": T("update aborted"), "uninstall-aborted": T("uninstall aborted"),
  "reinstall-failed": T("re-install failed"), "convert-failed": T("convert failed"), "update-failed": T("update failed"), "uninstall-failed": T("uninstall failed"), "adopt-failed": T("take-over failed"), "adopted-container": T("took over a container's interface"), "adopt-container-failed": T("container take-over failed"), failed: T("proc|failed") }));
// a node still AWAITING ENROLL never came up, so a "re-install" of it is really a first install — relabel the reinstall* states
const PROC_LABEL_FRESH = once(() => ({ reinstalling: T("installing"), reinstalled: T("installed"), "reinstalled-updated": T("installed and updated"),
  "reinstall-aborted": T("install aborted"), "reinstall-failed": T("install failed") }));
// The one way to name a proc state. `fresh` picks the first-install wording; an unknown state shows its key.
export const procLabel = (state, fresh) => (fresh && PROC_LABEL_FRESH()[state]) || PROC_LABEL()[state] || state;
// Lifecycle tag categories. inProc = an op actually running (violet clock, blocks actions). Terminals:
// success (green, ~5s, no ×), aborted (grey + ×), failed (red + error popup + ×) — all shown beside the real status.
export const procFailed  = s => !!s && /failed$/.test(s);
export const procAborted = s => !!s && /aborted$/.test(s);
export const procSuccess = s => s === "reinstalled" || s === "reinstalled-updated" || s === "converted-bare" || s === "converted-docker" || s === "updated" || s === "uptodate" || s === "adopted-container";   // i18n-keys
export const isUpdateState = s => s === "updating" || s === "updated" || s === "update-failed" || s === "update-aborted" || s === "uptodate";   // the whole UPDATE lifecycle lives ONLY in the dh-ver pill, never as a proc-tag beside the node title   // i18n-keys
export const inProc      = s => !!s && !procFailed(s) && !procAborted(s) && !procSuccess(s);
// in-progress proc-tag colour by op — converting→purple, uninstalling→red, everything else active (re-installing /
// updating / installing) → yellow. (pending→blue and ready→green are handled by the turn/iface lifecycle classes.)
export const procInClass = s => s === "uninstalling" ? "procuninstall" : (s || "").startsWith("converting") ? "procconvert" : "procbusy";   // i18n-keys
export const procErr = rec => (rec && rec.proc_err_key)
  ? T(rec.proc_err_key, srvVars(rec.proc_err_vars))
  : ((rec && rec.proc_err) || null);

export function procTag(state, onX, err, fresh) {
  const lbl = procLabel(state, fresh);
  if (procSuccess(state)) return err
    ? html`<span class="nstat procok tg-click" title=${T("What happened")}
        onClick=${e => { e.stopPropagation(); e.preventDefault(); openConfirm({ title: lbl, log: err, confirmLabel: T("Close") }); }}><${Ic} i="check"/> ${lbl}</span>`
    : html`<span class="nstat procok"><${Ic} i="check"/> ${lbl}</span>`;   // green, auto-clears (no ×)
  const xbtn = onX ? html`<button class="xbtn" title=${T("Dismiss — show the node's actual status")} onClick=${e => { e.stopPropagation(); e.preventDefault(); onX(e); }}><${Ic} i="x"/></button>` : null;
  if (procAborted(state)) return html`<span class="nstat procaborted"><${Ic} i="info"/> ${lbl}${xbtn}</span>`;
  if (procFailed(state)) {   // whole tag clickable → details popup (when there's a log tail), distinct hover, no caption
    const open = err ? (e => { e.stopPropagation(); e.preventDefault(); openConfirm({ title: lbl, log: err, confirmLabel: T("Close") }); }) : null;
    return html`<span class=${"nstat procfail" + (open ? " tg-click" : "")} onClick=${open}><${Ic} i="warn"/> ${lbl}${xbtn}</span>`;
  }
  return html`<span class=${"nstat " + procInClass(state)}><${Ic} i="clock"/> ${lbl}</span>`;   // in-progress (colour by op)
}
/* ── A server being worked on (1.8.14) ──
   One calm line in place of the warnings the work itself causes; the server holds those back (box_work). */
export const workRuns = n => inProc(workWord(n));
// What a card on its page says meanwhile: the work's own word while it runs; "starting" for a service that is not back yet
// in the first minutes after it. null: no work, the card says what it always says.
export const workTag = n => workRuns(n) ? html`<${StatusTag} cls=${workWord(n).startsWith("converting") ? "tg-convert" : "tg-busy"} icon="clock" label=${procLabel(n.work)} title=${T("This server is being worked on. What runs on it comes back by itself.")}/>` : null;
// …and as a sentence, where a window would say what the work itself causes. "": no work.
export const workSays = n => workRuns(n) ? T("This server is being worked on. What runs on it comes back by itself.") : n && n.work ? T("Checking that everything is back.") : "";
export const settleTag = () => html`<${StatusTag} cls="tg tg-pending" icon="clock" label=${T("tag|starting")} title=${T("Checking that everything is back.")}/>`;
const WORK_SAYS = once(() => ({   // word: [one server, several]
  updating: [T("*{v1}* is being updated."), T("*{v1}* are being updated.")],
  reinstalling: [T("*{v1}* is being re-installed."), T("*{v1}* are being re-installed.")],
  "converting-docker": [T("*{v1}* is moving to Docker."), T("*{v1}* are moving to Docker.")],
  "converting-bare": [T("*{v1}* is moving out of Docker."), T("*{v1}* are moving out of Docker.")],
  uninstalling: [T("*{v1}* is being uninstalled."), T("*{v1}* are being uninstalled.")],
  updated: [T("*{v1}* is updated."), T("*{v1}* are updated.")],
  reinstalled: [T("*{v1}* is re-installed."), T("*{v1}* are re-installed.")],
  "converted-docker": [T("*{v1}* has moved to Docker."), T("*{v1}* have moved to Docker.")],
  "converted-bare": [T("*{v1}* has moved out of Docker."), T("*{v1}* have moved out of Docker.")] }));
const workKey = w => w === "reinstalled-updated" ? "reinstalled" : w;
// What to expect: a short break while it runs, a check after it. An uninstall and a first install promise nothing.
const workTail = (w, many, first) => !inProc(w) ? T("Checking that everything is back.") : w === "uninstalling" || first ? ""
  : many ? T("Connections through these servers may drop for a moment.") : T("Connections through this server may drop for a moment.");
export function WorkLine({ w, names, first, bare }) {
  const k = WORK_SAYS()[workKey(w)], tail = workTail(w, names && names.length > 1, first);
  if (!k || (bare && !tail)) return null;
  return html`<div class=${"calm" + (inProc(w) ? "" : " ok") + (bare ? " bare" : "")}>${inProc(w) ? html`<svg class="calmspin" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 4v4h-4"/></svg>` : html`<${Ic} i="check"/>`}<span>${bare ? null
    : first ? Trich("*{v1}* is being installed.", { v1: names[0] }) : Trich(k[names.length > 1 ? 1 : 0], { v1: names.join(", ") })}${!bare && tail ? " " : ""}${tail}</span></div>`;
}
// The Overview's lines: servers doing the same share one; what runs goes first.
export function workLines(nodes) {
  const by = new Map();
  for (const n of nodes) { const w = workWord(n); if (!w || (n.status === "dangling" && !inProc(w))) continue;
    const first = n.status === "dangling" && w === "reinstalling", k = first ? n.id : workKey(w);
    if (!by.has(k)) by.set(k, { w, first, names: [] }); by.get(k).names.push(n.name); }
  return [...by.entries()].sort((a, b) => inProc(b[1].w) - inProc(a[1].w)).map(([k, x]) => html`<${WorkLine} key=${"w" + k} ...${x}/>`);
}
// The same in a window, for the servers it is about; one the panel has just started to hear again has no line of its own.
export function WorkNote({ ids }) {
  const at = (Store.nodes || []).filter(n => n.work && ids.includes(n.id)), lines = workLines(at);
  return lines.length ? html`<${Fragment}>${lines}<//>` : at.length ? html`<div class="hint">${workSays(at[0])}</div>` : null;
}
/* ── A server that waits for a restart (1.8.14) ──
   One line with the reason and the command, until it has been restarted: calm when it is only recommended, a warning when
   something does not work without it. r: the panel's word (reboot_of, host_reboot). name: the server; none = the panel's own
   server (r.node: a node is on it, and does not say it itself). local: the panel is on that server too. The panel only says it, there is no button. */
export function RestartLine({ r, name, local }) {
  const v = { v1: r.kernel };
  const head = r.down ? T("This server must be restarted.") : name ? T("Restart recommended.") : T("A restart of the panel's server is recommended.");
  const why = r.why === "awg" ? (r.down ? T("AmneziaWG interfaces can't come up until then: their module is ready only for the newer system kernel ({v1}).", v)
      : T("Until then AmneziaWG runs slower: its module is ready only for the newer system kernel ({v1}).", v))
    : r.why === "kernel" ? T("A newer system kernel ({v1}) is installed; it takes effect after a restart.", v) : T("System updates take effect after a restart.");
  const drop = !name && !r.node ? T("The panel and subscriptions are away for a minute or two.")
    : !name || local ? T("Connections through this server and the panel drop for a minute or two.") : T("Connections through this server drop for a minute or two.");
  return html`<div class=${"rst" + (r.down ? " warn" : "")}>${r.down ? html`<${Ic} i="warn"/>` : html`<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M12 3v8"/><path d="M6.3 7a8 8 0 1 0 11.4 0"/></svg>`}
    <span><b>${head}</b> ${why} ${drop}</span>
    <span class="rst-run">${name ? T("On the server {v1}, run:", { v1: name }) : T("On the panel's server, run:")}
      <button class="rst-cmd" title=${T("Copy")} onClick=${() => copy("sudo reboot")}>sudo reboot <${Ic} i="copy"/></button></span></div>`;
}
export function dismissNodeProc(id) {   // optimistic: drop the tag NOW, clear on the server in the background; re-poll only if it fails
  const n = (Store.nodes || []).find(x => x.id === id);
  if (n) { n.proc_status = null; n.proc_err = null; bus.emit(); }
  api.procClearNode(id).then(r => { if (r && r.ok === false) { toast(srvText(r) || T("Couldn't dismiss."), "err"); Store.poll(); } });
}
export function dismissHostProc() {   // optimistic
  Store.hostProc = null; Store.hostProcErr = null; bus.emit();
  api.procClearHost().then(r => { if (r && r.ok === false) { toast(srvText(r) || T("Couldn't dismiss."), "err"); Store.poll(); } });
}
export function Badge({ s, title }) {
  const ic = STATUS_ICON[s];
  // online → a glowing animated dot in the status colour (green), not a check — matches the turn badge
  if (s === "online") return html`<span class="badge b-online" title=${title || ""}><span class="sdot"></span>${statusLabel(s)}</span>`;
  return html`<span class=${"badge b-" + s + (ic ? " ic" : "")} title=${title || ""}>${ic ? html`<${Ic} i=${ic}/>` : null}${statusLabel(s)}</span>`;
}
// Access-lifecycle flag icon shown AFTER the status badge, but only when the badge doesn't already say it (i.e. the
// connectivity status — online / dangling / … — wasn't the neutral "ready" that the lifecycle overwrites). Red
// circle = blocked, red triangle = expired, orange triangle = about to expire. `it` = a reconciled peer or user.
export function lifecycleIcon(it, st) {
  if (!it) return null;
  st = st || it.status;
  if (it.disabled && st !== "disabled") return html`<span class="lc-ic lc-blocked" title=${T("status|Blocked")}><${Ic} i="off"/></span>`;
  if (it.expired && st !== "expired") return html`<span class="lc-ic lc-expired" title=${T("Access expired")}><${Ic} i="warn"/></span>`;
  if (it.expiring && st !== "expiring") return html`<span class="lc-ic lc-expiring" title=${T("About to expire")}><${Ic} i="warn"/></span>`;
  return null;
}

// inline metadata tag (protocol / interface / turn-proxy / generic) — the dense, colored
// row signature. iface tags take the node's colour via --tgc.
// the tags that describe a peer's deployment on a (node,iface): protocol + interface + turn-proxy.
// `muted` greys them out for inactive (offline / dangling / disconnected) rows.
// operator title of a turn-proxy (by service) on a node, if one was set — for the "Connected via" bubble
export function turnProxyTitle(node, service) {
  const tp = ((Store.stats[node] || {}).turn_proxies || []).find(x => x && x.service === service);
  return (tp && tp.title) || "";
}
// The interface badge for one peer-grid row (protocol + iface name). `notip` where it sits inside a status bubble's trigger.
export function gridIfaceTag(t, notip) {
  return html`<${Tag} kind=${targetType(t)} label=${t.iface} muted=${!t.online} gen3=${tgt3(t)} notip=${notip}/>`;
}
// …and for a GROUPED row, which stands for several deployments at once. Naming just the representative's
// interface there is simply wrong — the row is the peer, not that one deployment — so a peer on more than
// one interface gets a count instead, in the PRIMARY deployment's protocol colour, and lit whenever ANY of
// them is online (dimming it because the representative happens to be down would misreport a live peer).
// The full list is on hover, the same shape the turn-proxy badge uses.
export function gridIfacesTag(prim, all) {
  const ds = (all || []).filter(Boolean);
  if (ds.length < 2) return gridIfaceTag(prim);
  // The rows go straight into the popover (which is a `.deppop`), NOT inside `.tgt-frontlist` — that class
  // is a WRAPPING FLEX ROW meant for a handful of chips, and it laid the deployments out side by side.
  // One deployment per line, same as the +N bubble this sits beside.
  return html`<${Popover} hoverOnly cls="tgt-frontpop" popCls="iflistbub"
    trigger=${html`<${Tag} kind=${targetType(prim)} label=${T("{n} interfaces", { n: ds.length })} muted=${!ds.some(d => d.online)} gen3=${tgt3(prim)} notip=${true}/>`}>
    <span class="tgt-frontlbl">${T("This device's interfaces")}</span>
    ${ds.map(d => html`<div class="deprow" key=${tkey(d.node, d.iface)}>
      <span class="dep-name" style=${"color:" + (Store.nodeColor(d.node) || "var(--ink)")}>${Store.nodeName(d.node)}</span>
      <${Tag} kind=${targetType(d)} label=${d.iface} muted=${!d.online} gen3=${tgt3(d)}/>
      <span class="dep-ip addr">${d.ip || "—"}</span></div>`)}
  <//>`;
}
// Status badge for a peer-grid row. A peer ONLINE through a turn-proxy takes the fork colour on its status
// badge with a glowing animated dot, plus a "Connected via <fork> <title>" hover bubble — consistent in
// every grid regardless of which columns are shown. Otherwise the normal Badge.
const STATUS_REASONS = once(() => ({
  blocked: blockedReason(null),
  broken: T("the interface is up but this device's IP is outside its subnet — the record needs correcting, not the interface"),
  disabled: T("access is blocked — removed from every server until unblocked"),
  expired: T("the access date has passed — removed from every server until the date is extended"),
  expiring: T("the access date is coming up — will be removed from every server when it passes"),
}));
export const statusReason = s => STATUS_REASONS()[s] || "";
// The blocked "wrong params" hint, naming the datapath the deployment runs (wg → WireGuard, awg → AmneziaWG,
// unknown → both) so it points at the right knobs. Mirrors the dynamic reason reconcile.js sets peer-wide.
// The protocol name is INTERPOLATED, not concatenated: it lands mid-sentence, and only one language puts it there.
export function protoLabel(type) { return type === "awg" ? "AmneziaWG" : type === "wg" ? "WireGuard" : T("WireGuard or AmneziaWG"); }   // i18n-keys: protocol names
export function blockedReason(type) { return T("reaching the server but the handshake never completes — likely DPI / MTU / wrong {proto} params", { proto: protoLabel(type) }); }
// The other "restricted" signature: the handshake DOES complete, repeatedly, because the session will not
// hold. Mirrors the dynamic reason reconcile.js sets peer-wide.
export function churnReason() { return T("the tunnel keeps collapsing and being rebuilt — the session won't hold, which is what a filtered or DPI'd connection looks like"); }
// The "why" bubble for an Uncategorised peer, as a Popover rather than the CSS-only .turnbub: every peers
// grid lives inside `.panel`, which is `overflow:hidden` to clip the table to its rounded corners, so a bubble
// anchored inside it is CUT OFF at the panel's bottom edge — measured, 54px of a 112px bubble on the last row.
// Popover portals out and positions against the viewport, and flipFit puts it ABOVE the badge when the room
// below runs out. Same escape screen-nodes' platformPill already had to make, for the same reason.
// Shared, because the LIVE monitor renders a dot instead of a pill and has to say exactly the same thing.
export function uncatPop(trigger) {
  return html`<${Popover} hoverOnly flipFit cls="turnwrap" popCls="uncatpop" trigger=${trigger}>
    <div class="onpop-h" style="color:var(--partial)">${T("hdr|Encrypted DNS")}</div>
    <div class="onrow hrow"><span class="on-name">${T("This client resolves names over encrypted DNS, which the node can't see, so its hostname rules don't match and those sites leave by this node — rules by IP still route. Switch the client to plain DNS, move this node to an SNI mode, or turn on the interface's DoH / DoT / DoQ block.")}</span></div>
  <//>`;
}

export function gridStatusBadge(t, p, re) {
  const st = t.status || p.status;
  const reason = (t.down ? T("Interface {iface} is down — {why}", { iface: t.iface, why: t.down })
    // "restricted" now covers two failures. `t.fault` says which one this deployment hit, so the bubble
    // stops telling a peer whose session keeps collapsing that its handshake never completed.
    : st === "blocked" ? (t.fault === "churn" ? churnReason() : blockedReason(t.type))   // name THIS deployment's datapath (wg / awg) in the "wrong params" hint
    : (p.reason || statusReason(st))) || "";
  // UNCATEGORISED keeps the peer's real status word and recolours it, the same grammar `b-turn` uses for
  // "online, but via a proxy". Replacing the word with "Uncategorised" threw away something true — the peer
  // IS online — and only worked for peers that were; a Ready peer with a recent DoT hit would have been
  // mislabelled. The amber + warning triangle carry the caveat, the bubble carries the why, and the status
  // column keeps its width. Amber, not red: it works, it just isn't being category-routed.
  if (peerUncategorised(t) && !re && st !== "blocked" && st !== "faulty") {
    return uncatPop(html`<span class="badge b-uncat ic"><${Ic} i="warn"/>${statusLabel(st)}</span>`);
  }
  // A csqtt / WDTT deployment always comes in through its own turn server: the same badge, in that server's fork colour
  // (keylessVia, beside endpointCell) — once its node reports the server, so there is a colour to give. Not over a pinned
  // action failure: that bubble (below) is the row's only trace of it once the toast is gone.
  const kv = t.online && !t.viaTurn && !re ? keylessVia(t) : null;
  if (t.online && (t.viaTurn || (kv && kv.fork))) {
    const tf = kv ? kv.fork : turnFork(t.viaTurn), tn = kv ? kv.label : forkLabel(tf), tc = turnColor(tf);   // the id picks the colour, the name is shown
    const ptitle = kv ? "" : turnProxyTitle(t.node, t.viaTurn);
    return html`<span class="turnwrap" title="">
      <span class="badge b-turn" style=${"--tfc:" + tc}><span class="sdot"></span>${statusLabel(st)}</span>
      <span class="turnbub">${T("Connected via")} <span class="tg tg-turn" style=${"--tfc:" + tc}>${tn}</span>${ptitle ? html` <b class="turnbub-t">${ptitle}</b>` : null}</span></span>`;
  }
  // A pinned action failure (e.g. "node hasn't reported <iface> yet") rides the status as a hover bubble —
  // not a persistent inline chip cluttering the row. Dismiss from inside the bubble.
  if (re) {
    return html`<span class="turnwrap" title="">
      <${Badge} s=${st}/>
      <span class="turnbub statusbub err"><span class="statusbub-h" style="color:var(--dangling)"><${Ic} i="err"/>${T("Error")}</span>${re.msg}</span></span>`;
  }
  // Blocked / Faulty carry an explanation — show it in our own hover bubble (like the "Connected via" one) instead
  // of a native title, colour-headed with the status colour so the *why* reads at a glance.
  if ((st === "blocked" || st === "faulty") && reason) {
    const bc = "var(--fault)";
    return html`<span class="turnwrap" title="">
      <${Badge} s=${st}/>
      <span class="turnbub statusbub"><span class="statusbub-h" style=${"color:" + bc}><${Ic} i="warn"/>${statusLabel(st)}</span>${reason}</span></span>`;
  }
  return html`<${Badge} s=${st} title=${reason}/>`;
}
// A status Badge that, for the states carrying an explanation (Restricted / Faulty), shows the SAME hover
// bubble as the peers grid — so the peer view modal's badges explain *why* on hover, not just a native title.
export function badgeWithReason(st, reason) {
  reason = reason || statusReason(st);
  if ((st === "blocked" || st === "faulty") && reason) {
    return html`<span class="turnwrap" title=""><${Badge} s=${st}/>
      <span class="turnbub statusbub"><span class="statusbub-h" style="color:var(--fault)"><${Ic} i="warn"/>${statusLabel(st)}</span>${reason}</span></span>`;
  }
  return html`<${Badge} s=${st} title=${reason}/>`;
}
// Compact live-status dot for the connections monitor. Same turn language as the peer-grid status badge,
// scaled down to a single dot: online-via-turn → the fork-coloured glowing dot + "Connected via <fork>
// <title>" bubble; online (direct) → a green glowing dot; otherwise a neutral idle dot.
export function connDot(r) {
  if (r.online && r.viaTurn) {
    const tf = turnFork(r.viaTurn), tn = forkLabel(tf), tc = turnColor(tf), ptitle = turnProxyTitle(r.node, r.viaTurn);
    return html`<span class="turnwrap" title="">
      <span class="condot turn" style=${"--tfc:" + tc}></span>
      <span class="turnbub">${T("Connected via")} <span class="tg tg-turn" style=${"--tfc:" + tc}>${tn}</span>${ptitle ? html` <b class="turnbub-t">${ptitle}</b>` : null}</span></span>`;
  }
  return html`<span class=${"condot " + (r.online ? "on" : "off")} title=${r.online ? "online" : "idle"}></span>`;
}
// Endpoint cell for the live grids. A peer that came IN through a turn-proxy has its endpoint on the node's
// loopback (127.0.0.1) — the relay forwards locally — so instead of the bare IP show "turn-proxy" tinted with
// the fork colour + the same "Connected via <fork>" hover bubble the status dot uses.
//
// This holds once the peer goes OFFLINE too: wg keeps the last endpoint, so `via` is still "turn" and printing
// the raw 127.0.0.1 tells the operator nothing at all. Keep the attribution, dim it, and say "Last connected
// via". If the exact fork can no longer be resolved (the proxy was removed, or the node predates wg_sports) we
// still know it was relayed — say so rather than fall back to a loopback address.
//
// A csqtt / WDTT deployment always comes in through its own turn server, but reconcile gives it no `via` (that field
// carries wg meaning other widgets read), so it printed "—". It gets the same cell here, named after the server that
// carries it: the fork of that interface as its node reports it (matched by iface, as reconcile matches it), and the line
// for csqtt, as the interface card's badge. Only what the server's own report says: ONLINE is traffic now ("Connected
// via"); READY with the server's entry for the password (kwXfer, set exactly when the server reports holding it, bound to a
// device or not) is idle or never used — dimmed, the server named with no claim of a past connection (a keyless deployment has
// no last endpoint to remember). Ready with no entry (not shipped yet), creating, dangling or unknown name no path: "—".
// The kind is the target's own type, exactly as reconcile reads it: a target with none takes reconcile's WG path, and so
// does its cell (a plain WG row pays one compare).
function keylessVia(t) {
  const k = t.type;
  if (k !== "csqtt" && k !== "wdtt") return null;
  const r = ((Store.stats[t.node] || {})[k] || []).find(x => x && x.iface === t.iface);
  const fork = r ? (r.fork || (k === "csqtt" ? "csqtt" : "amurcanov")) : null, line = r && k === "csqtt" ? (r.line || CSQTT_DEFAULT_LINE) : "";
  return { fork, label: fork ? forkLabel(fork) + (line ? " " + line : "") : null };
}
export function endpointCell(t) {
  const obs = t.observed;
  const kv = keylessVia(t), ks = kv && (t.status === "online" || (t.status === "ready" && !!t.kwXfer)) ? kv : null;
  if (t.via === "turn" || ks) {
    const tf = ks ? ks.fork : t.viaTurn ? turnFork(t.viaTurn) : null, tn = ks ? ks.label : tf ? forkLabel(tf) : null;
    const tc = tf ? turnColor(tf) : "var(--dim)";
    const ptitle = !ks && t.viaTurn ? turnProxyTitle(t.node, t.viaTurn) : null;
    const verb = t.online ? T("Connected via") : ks ? "" : T("Last connected via");
    return html`<span class="turnwrap" title="">
      <span class=${"addr turnep" + (t.online ? "" : " off")} style=${"color:" + (t.online ? tc : "var(--dim)")}>${T("turn-proxy")}</span>
      <span class="turnbub">${verb ? verb + " " : null}${tn
          ? html`<span class="tg tg-turn" style=${"--tfc:" + tc}>${tn}</span>`
          : html`<span class="faint">${T("a turn-proxy")}</span>`}${ptitle ? html` <b class="turnbub-t">${ptitle}</b>` : null}</span></span>`;
  }
  return html`<span class="addr" title=${(obs && obs.endpoint) || ""}>${(obs && ipOf(obs.endpoint)) || "—"}</span>`;
}
// rate cell, green when traffic is flowing
// Throughput display perspective (Panel settings): node-reported rx/tx is from the NODE's view (rx=down,
// tx=up). "peers" flips it to the client's view — the peer's download is what the node uploads (tx), etc.
// dlul(rx, tx) returns [downValue, upValue] for whichever perspective is active. Numbers are unchanged;
// only which one is labelled ↓ vs ↑ swaps.
export const dlul = (rx, tx) => ((Store.panelSettings || {}).throughput_perspective === "peers") ? [tx || 0, rx || 0] : [rx || 0, tx || 0];
// ── the OTHER throughput display preference: which unit a speed is said in ──────────────────────────────
// BYTES by default — it is what the node counts, what the panel stores, and what totals are already shown
// in, so the two figures on one card agree. BITS are the opt-in, for reading the panel against a speed
// test, an ISP plan or a "1 Gbps port" without dividing by eight. The wire figure is bytes/s either way;
// only the wording changes, and it always names the unit (23.8 MB/s · 200 Mbit/s), never a bare "M/s".
//
// ⚠️ IT LIVES HERE, NOT IN util.js, FOR THE SAME REASON `dlul` DOES. util.js is LAYER 0 and store.js
// imports it, so reading a setting there would be an import cycle as well as a violation of the rule
// written at the top of that file. The arithmetic stays pure over there (`rateIn`/`niceScaleCeilIn`); this
// is the one place that knows what the operator chose, and every screen takes `rate` from here.
export const rateUnits = () => ((Store.panelSettings || {}).throughput_units === "bits" ? "bits" : "bytes");
export const rate = bps => rateIn(bps, rateUnits());
export const niceScaleCeil = bps => niceScaleCeilIn(bps, rateUnits());
export function rateCell(rx, tx) {
  const live = (rx || 0) + (tx || 0) > 0; const [d, u] = dlul(rx, tx);
  return html`<span class=${"ratecell" + (live ? " live" : "")}>↓ ${rate(d)} <span class="up">↑ ${rate(u)}</span></span>`;
}
// cumulative transfer cell — same down/up colours as rateCell (green ↓ / blue ↑ once anything moved). Takes
// already perspective-adjusted down/up byte totals.
export function xferCell(db, ub) {
  const has = (db || 0) + (ub || 0) > 0;
  return html`<span class=${"addr xfer" + (has ? " live" : "")}>↓ ${fmtBytes(db)} <span class="up">↑ ${fmtBytes(ub)}</span></span>`;
}

// "+N" pill listing a peer's other deployments. Hover OR click opens a bubble (click pins it for
// touch); each row is server name · interface tag · right-aligned IP. The bubble is position:fixed
// (anchored to the pill's rect) so the table's overflow:hidden can't clip it.
export function DepBadge({ others }) {
  const [open, setOpen] = useState(false);     // hover preview
  const [pinned, setPinned] = useState(false); // click-pinned (mobile / sticky)
  const [pos, setPos] = useState(null);
  const ref = useRef(null), popRef = useRef(null);   // ⚠️ popRef was read by onDoc and never made: a tap outside threw, nothing closed it
  const closeT = useRef(null);
  const show = open || pinned;
  const cancelClose = () => clearTimeout(closeT.current);
  const scheduleClose = () => { cancelClose(); closeT.current = setTimeout(() => setOpen(false), 140); };
  const place = () => { const el = ref.current; if (!el) return; const r = el.getBoundingClientRect(); setPos({ left: Math.round(r.left), top: Math.round(r.bottom + 6) }); };
  // a phone: the list is a sheet, as the updates list is (operator, 2026-10-29: the bubble would not close and looked thin)
  const rows = others.map(d => html`<div class="deprow" key=${tkey(d.node, d.iface)}>
        <span class="dep-name" style=${"color:" + (Store.nodeColor(d.node) || "var(--ink)")}>${Store.nodeName(d.node)}</span>
        <${Tag} kind=${targetType(d)} label=${d.iface} muted=${!d.online} gen3=${tgt3(d)}/>
        <span class="dep-ip addr">${d.ip || "—"}</span></div>`);
  if (isMobile()) return html`<span class="depmore" role="button" onClick=${e => { e.stopPropagation(); e.preventDefault();
      (_stack.length ? pushModal : openModal)(html`<${Sheet} title=${T("Other interfaces of this device")} noGuard=${true}
        foot=${html`<button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Close")}</button>`}><div class="m-deplist">${rows}</div><//>`); }}>+${others.length}</span>`;
  useEffect(() => {
    if (!show) return; place();
    const onMove = () => place();
    // ⚠️ THE DISMISSING TAP MUST NOT ALSO REACH WHAT IS UNDERNEATH. A pinned popover inside a
    // modal is the top layer; if the tap that closes it also lands on the sheet backdrop the
    // operator loses both at once. Eat the click this pointerdown precedes, once.
    const onDoc = e => { const t = e.target;
      if ((ref.current && ref.current.contains(t)) || (popRef.current && popRef.current.contains(t))) return;
      setPinned(false); setOpen(false);
      const eat = e2 => { e2.stopPropagation(); e2.preventDefault(); };
      document.addEventListener("click", eat, true);
      setTimeout(() => document.removeEventListener("click", eat, true), 350);
    };
    window.addEventListener("scroll", onMove, true); window.addEventListener("resize", onMove);
    if (pinned) document.addEventListener("pointerdown", onDoc, true);
    return () => { window.removeEventListener("scroll", onMove, true); window.removeEventListener("resize", onMove); document.removeEventListener("pointerdown", onDoc, true); };
  }, [show, pinned]);
  useEffect(() => () => clearTimeout(closeT.current), []);
  useNoNativeTitle(ref, show);
  return html`<span class=${"depmore" + (show ? " on" : "")} ref=${ref}
    onClick=${e => { e.stopPropagation(); setPinned(p => !p); }}
    onMouseEnter=${() => { cancelClose(); setOpen(true); }} onMouseLeave=${scheduleClose}>+${others.length}
    ${/* ⚠️ PORTALED, like every other bubble here — not merely for stacking contexts (Portal's own
          reason) but because this trigger is an INLINE span inside a table cell. A block-level child of
          an inline box splits it, and `position:fixed` does not save you: measured in the peers grid,
          hovering took the badge from 18px to 38.8px tall and the row from 49.5px to 60px, leaving a
          stray fragment of the split inline box under the cell. Rendering at <body> keeps the span a
          single unbroken inline box, so the row does not move at all. */""}
    ${show && pos ? html`<${Portal}><div class="deppop" ref=${popRef} style=${"left:" + pos.left + "px;top:" + pos.top + "px"}
      onClick=${e => e.stopPropagation()} onMouseEnter=${cancelClose} onMouseLeave=${scheduleClose}>
      ${rows}
    </div><//>` : null}
  </span>`;
}

// small ⓘ next to a pending/failed command — hover for the node's error, click to read it in full.
// `cls` tones it (e.g. "warn" = yellow for a non-fatal in-progress note); `title` overrides the modal heading.
export function CmdErr({ err, cls, title }) {
  if (!err) return null;   // clickable error icon → details popup (no native tooltip caption)
  return html`<span class=${"cmderr" + (cls ? " " + cls : "")} onClick=${e => { e.stopPropagation(); openConfirm({ title: title || T("Command failed on the node"), log: err, confirmLabel: T("Close") }); }}><${Ic} i="info"/></span>`;
}
// a status tag that, when it carries a node `msg`, makes the WHOLE tag clickable (opens the message) with
// a hover highlight + pointer — so the click target is the tag, not a tiny icon next to it.
export function StatusTag({ cls, icon, label, msg, title }) {
  const ic = icon ? html`<${Ic} i=${icon}/>` : null;
  if (!msg) return html`<span class=${cls} title=${title || ""}>${ic}${label}</span>`;   // plain (non-error) tag keeps its hint
  // an error/detail tag: the WHOLE tag is clickable (→ popup), distinct hover, no native caption
  return html`<span class=${cls + " tg-click"}
    onClick=${e => { e.preventDefault(); e.stopPropagation(); openConfirm({ title: title || T("Details"), log: msg, confirmLabel: T("Close") }); }}>${ic}${label}</span>`;
}

// ───────────────────────── form controls ─────────────────────────
// The app-wide on/off switch (34×19). Used for every enable/disable toggle in Settings.
export const Switch = ({ on, onChange, title, disabled }) => html`<label class=${"swt" + (disabled ? " swt-off" : "")} title=${title || ""}>
  <input type="checkbox" checked=${!!on} disabled=${!!disabled} onChange=${e => onChange(e.target.checked)}/><span class="track"></span><span class="knob"></span></label>`;
// The mechanics of a list that opens under (or over) its trigger: one hook for every dropdown — the single-choice
// `Dropdown` below and the log viewer's multi-choice lists and menu — so a fix to one reaches all of them.
// The caller renders the trigger inside `ref` and the popup (portalled, class `ddpop`) inside `popRef`, and wires
// `toggle`/`onBtnKey` to the trigger and `onPopKey` to the popup. `search` is the selector of a list's own
// search box: it takes the focus at every open and the keys typed on a row (instead of the type-ahead). `rows` is the selector of what the arrows
// walk; `minBelow` the room under the trigger below which the list opens upward; `clampW` keeps a list this wide
// inside the window.
//
// ⚠️ KEYBOARD IS NOT A NICETY HERE, IT IS THE COST OF LEAVING <select>. A native select gives arrows, Home/End,
// type-ahead, Enter and Escape for free, and every one of them is lost the moment it is replaced by <button>s — so a
// control adopted "because it looks designed" would quietly be a downgrade for anyone who does not use a mouse.
// Focus moves for real (rather than aria-activedescendant) because a row may hold its own control, and a real Tab has
// to be able to reach it.
// ⚠️ THE `ddpop` CLASS IS A CONTRACT. A Sheet and a pinned bubble stand aside for Enter and Escape while one is on the
// page (they test `document.querySelector(".ddpop")`), so every list built on this hook must keep the class.
export function usePopup({ keep = null, drop = "auto", onClose, disabled = false, rows = ".ddopt:not(:disabled)", minBelow = 240, clampW = 0, search = null } = {}) {
  const [open, setOpen] = useState(false), [pos, setPos] = useState(null);
  const ref = useRef(null), popRef = useRef(null);
  // "was this opened from the keyboard, and at which end" — a mouse open must NOT pull focus into the popup (it would
  // paint a focus ring nobody asked for); a keyboard open must, or the arrows have nothing to move.
  const kbd = useRef(null);
  const typed = useRef({ s: "", t: 0 });
  // ⚠️ CLOSING IS AN EVENT THE CALLER NEEDS. Anything a row is doing — a delete waiting to be confirmed, say — is state
  // that belongs to the OPEN popup, and there are six ways it can close (outside click, Escape, Tab, focus leaving,
  // choosing a row, the trigger again). Watching `open` fall is the one place that catches all of them.
  const wasOpen = useRef(false);
  useEffect(() => { if (wasOpen.current && !open && onClose) onClose(); wasOpen.current = open; }, [open]);
  // what belongs to this list: its trigger, its popup, and what the caller says (`keep`) — ONE test for every place that
  // asks (outside click, focus moving, Escape), so they cannot drift apart
  const inside = t => !!t && ((ref.current && ref.current.contains(t)) || (popRef.current && popRef.current.contains(t)) || !!(keep && keep(t)));
  // ⚠️ `drop:"up"` IS NOT A STYLE CHOICE. A caller that puts an editable form BELOW this control has to be able to say
  // so: left on auto, the list opens downward whenever there is room and lands squarely on the fields the operator
  // opened it to edit. Auto everywhere else — the geometry is right far more often than a caller's guess.
  const place = () => { const el = ref.current; if (!el) return; const r = el.getBoundingClientRect();
    const below = window.innerHeight - r.bottom - 12, above = r.top - 12;
    const flip = drop === "up" ? true : (below < minBelow && above > below);
    setPos({ left: Math.round(clampW ? Math.max(8, Math.min(r.left, window.innerWidth - clampW - 8)) : r.left),
             top: Math.round(flip ? r.top - 4 : r.bottom + 4), width: Math.round(r.width), flip,
             maxh: Math.max(180, Math.round(flip ? above : below) - 16) }); };
  // Back to the trigger on close, which is what a native select does and what keeps a keyboard user from being dumped
  // on <body> in the middle of a form. Guarded: a choice may unmount this very control.
  const shut = () => { setOpen(false); setPos(null); };   // the position goes in the same update: a reopened list never paints a frame at its last place
  const close = back => { shut(); kbd.current = null;
    if (back && ref.current) { const b = ref.current.matches("button") ? ref.current : ref.current.querySelector("button"); if (b) b.focus(); } };
  const rowEls = () => (popRef.current ? [...popRef.current.querySelectorAll(rows)] : []);
  const focusAt = el => { if (!el) return; el.focus(); el.scrollIntoView({ block: "nearest" }); };
  const moveTo = i => { const els = rowEls(); if (els.length) focusAt(els[Math.max(0, Math.min(els.length - 1, i))]); };
  const moveBy = d => { const els = rowEls(); const i = els.indexOf(document.activeElement);
    moveTo(i < 0 ? (d > 0 ? 0 : els.length - 1) : i + d); };
  // Type-ahead, the half of a native select nobody notices until it is gone. A single repeated letter CYCLES through
  // the rows starting with it (search from the row after the current one); a longer buffer searches from the top, so
  // "wa" always finds the same row whatever is focused. 700ms to type the next character.
  const typeAhead = ch => {
    const now = Date.now();
    typed.current = { s: (now - typed.current.t < 700 ? typed.current.s : "") + ch.toLowerCase(), t: now };
    const els = rowEls(), q = typed.current.s;
    const from = Math.max(0, els.indexOf(document.activeElement));
    const order = q.length === 1 ? [...els.slice(from + 1), ...els.slice(0, from + 1)] : els;
    focusAt(order.find(el => (el.textContent || "").trim().toLowerCase().startsWith(q)));
  };
  useEffect(() => { if (!open) return; place();
    // only a scroll that moves the trigger re-places the list — a log stream scrolling under it (it follows new lines
    // many times a second) does not
    const onMove = e => { const t = e && e.target;
      if (t && t !== document && t.contains && ref.current && !t.contains(ref.current)) return; place(); };
    // ⚠️ `keep` IS A THIRD "INSIDE", AND IT IS A PREDICATE RATHER THAN A REF ON PURPOSE. A caller can put a form beside
    // the list that belongs to it — editing a row's title while the row is on screen — and without this the first
    // click into that form counts as clicking away and dismisses the very list the form was opened from. A ref is not
    // enough either: such a form holds controls whose own popups are PORTALLED to the body, so a click in one is not
    // `contains`-inside anything the caller can name. Only the caller knows what belongs to it, so the caller answers.
    const onDoc = e => { if (!inside(e.target)) shut(); };
    // focus moving to anywhere that is not the list's closes it, as a native select does — watched on the document, so
    // it holds where a click does not focus a button (Safari, macOS Firefox) and no blur ever fires on the trigger. A
    // `keep` form is the list's too: clicking into its field moves the focus there, and must not close the list.
    const onFocus = e => { if (!inside(e.target)) shut(); };
    // in the capture phase, and marked: a layer behind the list (the full-screen log viewer) leaves a handled one alone.
    // ⚠️ ONLY WHEN THE KEY IS THE LIST'S — pressed in it, on its trigger, or on nothing. A field elsewhere owns its own
    // Escape (a draft it discards, a search it clears, an IME composition): taking it there would close the list, pull the
    // focus back to the trigger and keep the field from ever seeing the key.
    // A form the list owns (`keep`) is the list's too: the list closes with it, and its own Escape still runs (no refocus,
    // nothing prevented). An IME composition's Escape is the composition's.
    const onKey = e => { if (e.key !== "Escape" || e.isComposing) return; const t = e.target;
      const ours = !t || t === document.body || t === document.documentElement
        || (ref.current && ref.current.contains(t)) || (popRef.current && popRef.current.contains(t));
      if (ours) { e.preventDefault(); close(true); } else if (keep && keep(t)) close(false); };
    window.addEventListener("scroll", onMove, true); window.addEventListener("resize", onMove);
    document.addEventListener("pointerdown", onDoc, true); document.addEventListener("keydown", onKey, true);
    document.addEventListener("focusin", onFocus, true);
    return () => { window.removeEventListener("scroll", onMove, true); window.removeEventListener("resize", onMove);
      document.removeEventListener("pointerdown", onDoc, true); document.removeEventListener("keydown", onKey, true);
      document.removeEventListener("focusin", onFocus, true); };
    // `drop` is a dependency because the caller changes it WHILE the list is open — the form that must not be covered
    // appears after the list was opened, so a placement fixed at open time would be the wrong one.
  }, [open, drop]);
  // Land on the SELECTED row, not the first one — opening a 40-node list on "Auto" and making the operator arrow down to
  // what is already chosen is the thing this control exists to be better than.
  // A list with a search box of its own: the box takes the focus at every open, mouse or keyboard.
  useEffect(() => { if (!open || !pos || !search || !popRef.current || isMobile()) return;   // a phone: no keyboard over the list
    const s = popRef.current.querySelector(search); if (s) { kbd.current = null; s.focus(); } }, [open, !!pos]);
  useEffect(() => {
    if (!open || !pos || !kbd.current) return;
    const els = rowEls(); const at = kbd.current; kbd.current = null;
    if (els.length) focusAt(els.find(el => el.classList.contains("sel")) || els[at === "last" ? els.length - 1 : 0]);
  }, [open, !!pos]);
  const onPopKey = e => {
    const k = e.key, t = e.target, inField = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA");
    if (e.isComposing) return;                                // an IME composition owns its keys, Escape included
    if (k === "Tab") { shut(); return; }              // let focus carry on out of the popup naturally
    if (k === "ArrowDown") { e.preventDefault(); moveBy(1); return; }
    if (k === "ArrowUp") { e.preventDefault(); moveBy(-1); return; }
    if (inField) return;                                      // a row's own field (or a search box) owns its typing
    if (k === "Home") { e.preventDefault(); moveTo(0); return; }
    if (k === "End") { e.preventDefault(); moveTo(1e9); return; }
    if (k.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey && /\S/.test(k)) {
      // a key typed on a row of a list with a search box goes to the box: focused here, during keydown, the browser
      // delivers the character to it (nothing is prevented)
      const s = search && popRef.current && popRef.current.querySelector(search);
      if (s) { s.focus(); return; }
      e.preventDefault(); typeAhead(k); }
  };
  const onBtnKey = e => {
    if (disabled || (e.key !== "ArrowDown" && e.key !== "ArrowUp")) return;
    e.preventDefault();
    const at = e.key === "ArrowUp" ? "last" : "first";
    if (open) { const els = rowEls(); if (els.length) focusAt(els.find(el => el.classList.contains("sel")) || els[at === "last" ? els.length - 1 : 0]); return; }
    kbd.current = at; setOpen(true);
  };
  // the trigger's click: a keyboard "click" (Enter, Space: detail 0) opens with the focus in the list
  const toggle = e => { if (disabled) return; const willOpen = !open; kbd.current = willOpen && e && e.detail === 0 ? "first" : null;
    if (willOpen) setOpen(true); else shut(); };
  return { open, setOpen, pos, ref, popRef, close, toggle, onBtnKey, onPopKey };
}

// Reusable styled dropdown — a drop-in for a native <select> so every dropdown in the app shares one look (the
// OS-rendered <select> option list can't be styled, hence this). `options` is a flat [{value,label,disabled}] or
// grouped [{group,items:[…]}]. `short(label)` optionally shortens the CLOSED label (e.g. cut at a comma).
//
// AN OPTION MAY ALSO CARRY:
//   title      a tooltip — the one thing a native <option> could do that this could not
//   className  an extra class, for a row that is a MODE rather than one more value in the list
//   refuse     a sentence: the row is shown and stays reachable, but CHOOSING it says this instead. For a
//              row whose own `extra` control is what unblocks it — refusing silently would leave the
//              operator clicking a row that does nothing, with the fix sitting inches to its right.
//   extra      a control rendered beside the label, inside the row (a switch, a count, a mini button).
//              This is why an option is a <div class="ddrow"> wrapping the <button>: nesting one
//              interactive element inside another is invalid HTML and the inner one stops receiving
//              clicks in some browsers, so the row's own control has to be a SIBLING of the option.
export function Dropdown({ value, onChange, options, className, placeholder, disabled, short, ariaLabel, title, onClose, closeRef, keep = null, drop = "auto" }) {
  const P = usePopup({ keep, drop, onClose, disabled });
  const flat = (options || []).flatMap(o => o.items ? o.items : [o]);
  const cur = flat.find(o => String(o.value) === String(value));
  const curLabel = cur ? (short ? short(cur.label) : cur.label) : (placeholder || "");
  // ⚠️ A ROW'S OWN CONTROL CANNOT CLOSE THE POPUP BY ITSELF. It stops propagation (or the click would also choose the
  // row), and the outside-click handler ignores anything INSIDE the popup — so a control that opens a sheet left the
  // list sitting on top of it, and one that opens a form below the field left the form hidden underneath. Handed out
  // the same way `Sheet` hands out its guarded close. No refocus: whatever the control opened takes the focus.
  if (closeRef) closeRef.current = () => P.close(false);
  const opt = o => {
    const sel = String(o.value) === String(value);
    const btn = html`<button type="button" role="option" aria-selected=${sel ? "true" : "false"}
      disabled=${o.disabled} title=${o.title || ""} aria-disabled=${o.refuse ? "true" : undefined}
      class=${"ddopt" + (sel ? " sel" : "") + (o.disabled ? " off" : "") + (o.className ? " " + o.className : "")}
      onClick=${() => { if (o.disabled) return;
        // REFUSED, AND SAID SO. The popup stays open on purpose: whatever unblocks the row is in the row.
        if (o.refuse) return toast(o.refuse, "info");
        onChange(o.value); P.close(true); }}>${o.label}</button>`;
    // THE WHOLE ROW CARRIES THE SELECTION, not just the label button — a tint that stops short of the
    // row's own control reads as a rendering fault rather than as a selected row.
    return o.extra ? html`<div class=${"ddrow" + (sel ? " sel" : "")}>${btn}<span class="ddx">${o.extra}</span></div>` : btn;
  };
  return html`<div class=${"dropdown " + (className || "")} ref=${P.ref}>
    <button type="button" class=${"ddbtn" + (P.open ? " on" : "")} disabled=${disabled}
      aria-haspopup="listbox" aria-expanded=${P.open ? "true" : "false"} aria-label=${ariaLabel || ""}
      title=${title || ""} onKeyDown=${P.onBtnKey} onClick=${P.toggle}>
      <span class="ddlbl">${curLabel}</span><span class="catpick-caret">▾</span></button>
    ${P.open && P.pos ? html`<${Portal}><div ref=${P.popRef} role="listbox" tabindex="-1"
        onKeyDown=${P.onPopKey}
        class=${"ddpop" + (P.pos.flip ? " flip" : "")} style=${"left:" + P.pos.left + "px;top:" + P.pos.top + "px;min-width:" + P.pos.width + "px;--ddmaxh:" + P.pos.maxh + "px"}>
      ${(options || []).map(o => o.items
        ? html`<div role="group" aria-label=${o.group}><div class="ddgrp">${o.group}</div>${o.items.map(opt)}</div>`
        : opt(o))}
    </div><//>` : null}
  </div>`;
}
// grow a textarea to fit its content (starts at one row like a textbox, expands as lines wrap)
export const autoGrow = el => { if (!el) return; el.style.height = "auto"; el.style.height = el.scrollHeight + "px"; };
// Reusable collapsible section (interface + turn-proxy modals): a full-width header (caret · title · right-aligned
// summary) with the body shown only when open. Controlled — parent owns the `open` boolean + `onToggle`. `summary`
// is optional JSX/text; `sumCls` ("on" → green count, "route" → rose count) tints a <b> inside it.
export function Disclosure({ title, summary, sumCls, open, onToggle, children }) {
  return html`<${Fragment}>
    <button type="button" class=${"disc" + (open ? " open" : "")} onClick=${onToggle}>
      <span class="disc-car">▸</span><span class="disc-t">${title}</span>
      ${summary != null ? html`<span class=${"disc-sum" + (sumCls ? " " + sumCls : "")}>${summary}</span>` : null}
    </button>
    ${open ? html`<div class="disc-body">${children}</div>` : null}
  <//>`;
}

// ── a list sized by the fleet, not by the operator ──────────────────────────────────────────────────────────────────────────
// Everything must read as well with 2 rows as with 200 (operator, 2026-09-14): a list whose length the fleet decides is
// paged, 15 rows at a time, with the panel's own pager markup (Activity's). Shared by the Networks window and the user sheet.
export const LIST_PAGE = 15;
export const pageSlice = (list, page) => list.slice((page - 1) * LIST_PAGE, page * LIST_PAGE);
export function ListPager({ page, setPage, total }) {
  if (total <= LIST_PAGE) return null;
  const pages = Math.ceil(total / LIST_PAGE);
  return html`<div class="pager netpager">
    <span class="pager-info">${T("{from}–{to} of {total}", { from: (page - 1) * LIST_PAGE + 1, to: Math.min(page * LIST_PAGE, total), total })}</span>
    <button type="button" class="btn btn-ghost" disabled=${page <= 1} onClick=${() => setPage(page - 1)}>${T("‹ Prev")}</button>
    <span class="pager-pg">${page} / ${pages}</span>
    <button type="button" class="btn btn-ghost" disabled=${page >= pages} onClick=${() => setPage(page + 1)}>${T("Next ›")}</button>
  </div>`;
}

// ── a list capped inside a hover bubble ─────────────────────────────────────────────────────────────────────────────────────
// A bubble shows the first rows of a long list and a line for the rest. That line costs a row, so it is only worth it when it
// stands for at least TWO: up to cap+1 rows show in full ("…and 1 more" in place of the one row it hides is never the answer),
// past that the first `cap` show and the line says how many more — and opens them, in place, since the bubble is where the
// reader already is (operator, 2026-09-17). The bubble's own max-height scrolls a long expansion. `capShown` is the same rule
// for a caller that renders the rows itself.
export const capShown = (n, cap) => (n <= cap + 1 ? n : cap);
export function useCapped(items, cap = 6) {
  const [all, setAll] = useState(false);
  const list = items || [], n = list.length;
  const shown = all ? n : capShown(n, cap);
  const btn = (label, v) => html`<button type="button" class="bub-more" onClick=${e => { e.stopPropagation(); setAll(v); }}>${label}</button>`;
  return [list.slice(0, shown), n > shown ? btn(T("+{v1} more", { v1: n - shown }), true) : (all && n > cap + 1 ? btn(T("show fewer"), false) : null)];
}
export function CapList({ items, cap = 6, row }) {
  const [shown, more] = useCapped(items, cap);
  return html`<${Fragment}>${shown.map(row)}${more}<//>`;
}

// dropdown of a node's known IPs + a trailing free-text "Custom IP / Host…". Shared by the interface
// endpoint field and the turn-proxy listen-IP field so they look/behave identically. Parent owns the
// sel/custom state; resolve the chosen value with ipPickerVal(sel, custom).
// `auto` (a label) puts "Auto" first: the server follows the node's address (js/turn.js turnHostVal; the panel resolves it).
export function IpPicker({ ips, sel, setSel, custom, setCustom, placeholder, auto }) {
  return html`<${Fragment}>
    <${Dropdown} value=${sel} onChange=${v => setSel(v)} options=${[
      ...(auto ? [{ value: HOST_AUTO, label: auto }] : []),
      ...(ips || []).filter(ip => !isPrivIp(ip)).map(ip => ({ value: ip, label: ip })),
      { value: "__custom__", label: T("Custom IP / Host…") }]}/>
    ${sel === "__custom__" ? html`<input style="margin-top:6px" value=${custom} onInput=${e => setCustom(e.target.value)} placeholder=${placeholder || "203.0.113.7"} autocomplete="off"/>` : null}
  <//>`;
}

// ── interface/WDTT op lifecycle: the same optimistic badge treatment nodes get ───────────────────
export function trackIfaceOps() {
  const now = Date.now();
  for (const key of Object.keys(Store.ifaceOp)) {
    const op = Store.ifaceOp[key];
    if (op.phase !== "busy") { if (op.until && now > op.until) delete Store.ifaceOp[key]; continue; }
    if (IFOP_PANEL.has(op.verb)) continue;   // panel-side: settled by its own handler, not by watching the node
    const cut = key.indexOf("|"); const node = key.slice(0, cut), iface = key.slice(cut + 1);
    const nrec = (Store.nodes || []).find(n => n.id === node) || {};
    // WDTT lives in snap.wdtt, csqtt in snap.csqtt — not snap.interfaces. ⚠️ csqtt was read from snap.interfaces, where it is
    // not: nothing read as "up", so a Start said "Started" at once and the page offered Start again while the node was still
    // bringing it up (operator, 2026-10-29)
    const _snap = Store.stats[node] || {};
    const _wSnap = (_snap.wdtt || []).find(w => w && w.iface === iface) || (_snap.csqtt || []).find(c => c && c.iface === iface);
    const istate = _wSnap
      ? { down: _wSnap.active !== "active" && !_wSnap.stopped, stopped: !!_wSnap.stopped }   // active state from the WDTT readback
      : (((Store.stats[node] || {}).interfaces || {})[iface] || {});
    const down = !!istate.down, stopped = !!istate.stopped, notup = down || stopped;   // a stopped iface reports `stopped`, not `down`
    // a server that is not up and waits for its program, or tries again to get it (card 17): the card says which, never «timed out»
    if ((notup || !_wSnap) && op.verb !== "stop" && (nrec.fetch || {})[iface] !== undefined) { delete Store.ifaceOp[key]; continue; }
    const cerr = (nrec.cmd_errors || {})[iface];
    const starting = (nrec.starting || []).includes(iface);   // panel requests still queued (cleared once the snapshot reflects)
    const stopping = (nrec.stopping || []).includes(iface);
    const restarting = (nrec.restarting || []).includes(iface);
    let done = null;   // { phase, err }
    if (op.verb === "apply") {                                 // up iface live-apply (no restart) → time-based
      if (cerr && now - op.started > 4000) done = { phase: "fail", err: cerr };
      else if (now - op.started > 6000) done = { phase: "ok" };   // node has had a sync to pick it up
    } else if (_wSnap && (op.verb === "start" || op.verb === "stop")) {
      // a WDTT / csqtt server: the node never lists it in starting/stopping, takes the flag on its next sync and then brings a
      // service up — the 8 s "no request queued" rule below called a start that was still on its way "didn't come up", and that
      // tag stayed while the server ran (operator, 2026-10-29). Done when the readback says so; failed on the node's error or
      // after a minute.
      const there = op.verb === "start" ? !notup : notup;
      if (there) done = { phase: "ok" };
      else if (cerr && now - op.started > 4000) done = { phase: "fail", err: cerr };
      else if (now - op.started > 60000) done = { phase: "fail", err: cerr || T("timed out") };
    } else if (op.verb === "start") {                          // success once the iface is actually UP (not just "not down")
      if (!notup) done = { phase: "ok" };
      else if (cerr && now - op.started > 4000) done = { phase: "fail", err: cerr };
      else if (!starting && now - op.started > 8000) done = { phase: "fail", err: cerr || T("the interface didn't come up") };
      else if (now - op.started > 20000) done = { phase: "fail", err: cerr || T("timed out") };
    } else if (op.verb === "stop") {                           // success once it's actually down/stopped
      if (notup) done = { phase: "ok" };
      else if (cerr && now - op.started > 4000) done = { phase: "fail", err: cerr };
      else if (!stopping && now - op.started > 8000) done = { phase: "fail", err: cerr || T("the interface didn't stop") };
      else if (now - op.started > 20000) done = { phase: "fail", err: cerr || T("timed out") };
    } else {                                                   // RESTART of an up iface → done when the request clears + it's up
      if (down && cerr) done = { phase: "fail", err: cerr };
      else if (!restarting && now - op.started > 6000) done = down ? { phase: "fail", err: cerr || T("didn't come back up") } : { phase: "ok" };
      else if (now - op.started > 18000) done = down ? { phase: "fail", err: cerr || T("didn't come back up") } : { phase: "ok" };
    }
    if (done) {
      const ms = done.phase === "ok" ? 5000 : 10000;
      Store.ifaceOp[key] = { verb: op.verb, phase: done.phase, until: now + ms, err: done.err || "" };
      setTimeout(() => Store.apply(), 0);        // re-render NOW so the done tag shows on the current screen
      setTimeout(() => Store.apply(), ms + 100); // and again to clear it when it expires
    }
  }
}

// WDTT lifecycle — same optimistic op badge as a normal interface. start/stop ride the `stopped` flag (the node
// enable/disable-s the swg-wdtt service); restart is a nonce the node picks up (systemctl restart). trackIfaceOps
// drives the badge, reading the WDTT snapshot's active state (not snap.interfaces).
export async function startOrRestartWdtt(node, iface, verb) {
  const key = node + "|" + iface;
  Store.ifaceOp[key] = { verb, phase: "busy", started: Date.now() }; Store.apply();
  const body = { node, iface };
  if (verb === "stop") body.stopped = true;
  else if (verb === "start") body.stopped = false;
  else body.restart = Date.now();   // restart nonce → node systemctl restart
  const r = await api.wdttSet(body);
  if (!r.ok) {
    Store.ifaceOp[key] = { verb, phase: "fail", until: Date.now() + 10000, err: srvText(r) || T("request failed") };
    Store.apply(); setTimeout(() => Store.apply(), 10100); return;
  }
  await Store.poll();
}

export async function startOrRestartCsqtt(node, iface, verb) {
  const key = node + "|" + iface;
  Store.ifaceOp[key] = { verb, phase: "busy", started: Date.now() }; Store.apply();
  const body = { node, iface };
  if (verb === "stop") body.stopped = true;
  else if (verb === "start") body.stopped = false;
  else body.restart = Date.now();   // restart nonce → node systemctl restart
  const r = await api.csqttSet(body);
  if (!r.ok) {
    Store.ifaceOp[key] = { verb, phase: "fail", until: Date.now() + 10000, err: srvText(r) || T("request failed") };
    Store.apply(); setTimeout(() => Store.apply(), 10100); return;
  }
  await Store.poll();
}

// pinned, explained failure for a row's last action; dismissable
export function RowError({ k }) {
  const e = rowError(k);
  if (!e) return null;
  return html`<span class="rowerr" title=${e.msg}><${Ic} i="err"/> ${e.msg}<button class="rowerr-x" onClick=${() => dismissError(k)}>×</button></span>`;
}

// dropdown of the node's internet IPs (already excludes wg/awg/swg/docker) + an Auto option; keeps a
// current custom value (e.g. a hostname ingress) selectable even if it isn't in the reported IP list.
// IP picker: only the node's PUBLIC (internet-routable) IPs are listed; internal/private IPs are hidden.
// A "Use custom IP…" entry reveals a free-text field for any address not in the list (also how an already-set
// private/custom value is shown — preserved, editable). value "" = the Auto option.
/* ── DOES THIS HOST LAND ON THIS BOX? ──────────────────────────────────────────────────────────
   For any field the node must BIND, a hostname is a perfectly good answer — but only if it resolves
   to an address this node actually has, or the service dies with `bind: cannot assign requested
   address`. The old test was membership in the node's IP list, which is not that question: it flags
   EVERY hostname, correct ones included, and so trained the operator to ignore it. It also stayed
   silent on the case that actually bites — a name that used to point here and now points at the box
   this node was migrated away from.

   So ask. The browser cannot resolve, the panel can; the answer is compared against the addresses the
   node reports. Returns "" (nothing to say), "checking", "ok" or "bad" — callers warn only on "bad".
   Debounced, because it runs on every keystroke of a hand-typed host. */
const _resolveCache = new Map();
export function useHostOnNode(host, ips) {
  const [state, setState] = useState("");
  useEffect(() => {
    const h = String(host || "").trim().toLowerCase().replace(/\.$/, "");
    const have = (ips || []).filter(Boolean);
    if (!h) { setState(""); return; }
    // ⚠️ THE SILENCE RULE COMES FIRST, for an IP literal as much as for a name. It used to sit BELOW the
    // literal branch, so a node that had not reported its addresses yet (a fresh enrolment, a node that has
    // been down since this panel booted) made every typed address answer "bad" — a warning built entirely
    // out of missing data. "I cannot compare" is not "that is wrong".
    if (!have.length) { setState(""); return; }          // nothing to compare against yet — say nothing
    if (/^[\d.]+$/.test(h) || h.includes(":")) {        // an IP literal answers itself
      setState(have.includes(h) || ["0.0.0.0", "::", "*"].includes(h) ? "ok" : "bad");
      return;
    }
    if (_resolveCache.has(h)) {
      const got = _resolveCache.get(h);
      setState(got.some(ip => have.includes(ip)) ? "ok" : "bad");
      return;
    }
    setState("checking");
    let dead = false;
    const t = setTimeout(async () => {
      try {
        const r = await api.resolveHost(h);
        const got = ((r && r.data && r.data.ips) || []);
        _resolveCache.set(h, got);
        if (!dead) setState(got.some(ip => have.includes(ip)) ? "ok" : "bad");
      } catch (_) { if (!dead) setState(""); }            // can't tell → don't cry wolf
    }, 450);
    return () => { dead = true; clearTimeout(t); };
  }, [String(host || ""), (ips || []).join(",")]);
  return state;
}

/* ── IS THIS DEVICE AN EXIT ON THIS NODE? ──────────────────────────────────────────────────────
   useHostOnNode's twin, and deliberately built to the same shape rather than to a new one: the operator
   types a device name, and the honest answer has the SAME four states with the same silence rule.

     ""        nothing to say — the node has never reported, is stale, or runs a build that does not send
               its exit devices at all (three of four nodes on this fleet, the day this shipped). NOT a
               warning, and never rendered as one.
     checking  asked, waiting.
     ok        the node reported its exit devices, this name is one of them, and its ROLE allows it.
     bad       the ONLY state that warns — and it carries `why` so the caller can say which sentence:
               a role refusal ("that is this node's own interface", "that is Exit via node → P") or,
               when `why` is empty, the node answered and simply has no such device.

   A boolean would collapse "not reported yet", "node is stale" and "no such device" into one red answer,
   which is this project's most-repeated bug. `bad` has to be a POSITIVE finding: the node answered, and
   the answer did not contain this name.

   ⚠️ THE PANEL ANSWERS, NOT THIS. The verdict needs the node's snapshot AND its roles, and the SPA holds
   most of that — which is exactly how a second copy of the grammar would look easy and then drift. One
   reader. Unlike resolveHost there is nothing external to wait for, so the round trip is local and cheap;
   debounced anyway, because it runs on every keystroke. */
/* ⚠️ THIS CACHE EXPIRES, AND NEVER HOLDS AN "I CANNOT SAY". `useHostOnNode`'s twin caches DNS for the
   page's life, which is fine for an answer that barely moves. This one is about a DEVICE and a NODE: the
   device can be created or torn down while the sheet is open, and the node can come back from stale. A
   permanent cache would pin the field to whichever answer it happened to get first — and the worst one to
   pin is `known: null`, the transient "ask me again" state, which would leave the field silent for ever on
   a node that started reporting one second later. So: a short TTL, and null answers are not stored at all. */
const _exitCache = new Map();
const _EXIT_TTL_MS = 15000;
export function useExitDeviceOnNode(node, dev, iface) {
  const [v, setV] = useState({ state: "", why: "", up: null, bootPersist: null });
  useEffect(() => {
    const d = String(dev || "").trim();
    if (!node || !d) { setV({ state: "", why: "", up: null, bootPersist: null }); return; }
    const key = node + "|" + d + "|" + (iface || "");
    const shape = r => {
      const k = r.known, why = r.why_not || "";
      // ROLE FIRST. A managed interface is not "no such device" — it plainly exists; saying so would be
      // false and would send the operator looking for a typo they did not make.
      if (why) return { state: "bad", why, up: r.up, bootPersist: r.boot_persist };
      if (k === true) return { state: "ok", why: "", up: r.up, bootPersist: r.boot_persist };
      if (k === false) return { state: "bad", why: "", up: null, bootPersist: null };
      return { state: "", why: "", up: null, bootPersist: null };   // k == null → we cannot say
    };
    const hit = _exitCache.get(key);
    if (hit && (Date.now() - hit.at) < _EXIT_TTL_MS) { setV(shape(hit.d)); return; }
    setV({ state: "checking", why: "", up: null, bootPersist: null });
    let dead = false;
    const t = setTimeout(async () => {
      try {
        const r = await api.exitCheck(node, d, iface);
        const data = (r && r.data) || null;
        if (!data) { if (!dead) setV({ state: "", why: "", up: null, bootPersist: null }); return; }
        // A role refusal is durable (it is about what this device IS); `known` is a snapshot fact and
        // `null` is the transient one. Cache the first, never the last.
        if (data.why_not || data.known !== null) _exitCache.set(key, { at: Date.now(), d: data });
        if (!dead) setV(shape(data));
      } catch (_) { if (!dead) setV({ state: "", why: "", up: null, bootPersist: null }); }   // can't tell → don't cry wolf
    }, 450);
    return () => { dead = true; clearTimeout(t); };
  }, [node, String(dev || ""), iface || ""]);
  return v;
}

/** ONE SENTENCE PER REFUSAL CODE, and one copy of them. `exit_device_refusal` on the server answers with a
 *  CODE; this is where that code becomes something an operator can act on. It lived inside `ExitDevicePick`,
 *  which meant the picker could explain a refusal and nothing else could — so a save that was refused
 *  reached the operator as the raw code in a toast ("exit device refused: nic_nogw") while the sentence for
 *  it sat three lines away. Exported so the save path shows the same words the picker does.
 *
 *  `value` is the device the sentence is about; the codes that do not name one ignore it. */
export const exitRefusalSentences = (value) => ({

    self: T("An interface can't exit through itself."),
    mesh: T("That's a mesh link — send traffic there with “Forward to node”, which sets up the return path too."),
    managed: T("That's an interface this node serves clients on, not a way out of it."),
    ingress: T("That's a server device clients arrive on, not a way out."),
    loopback: T("Loopback isn't a way out of this node."),
    name: T("Not a usable device name — up to 15 characters: letters, digits, dot, dash or underscore."),
    imported: T("This node already runs that device for one of its own exits — pick that exit instead."),
    // ⚠️ THREE SENTENCES FOR THE CARD, because the one flat refusal became three verdicts and they are
    // not interchangeable. Each names something the operator can act on — which is the whole idiom here.
    //   `nic`       we have no data: this node has not reported gateways. NOT a claim about the card.
    //   `nic_nogw`  the card has no way off the box. Two ways to give it one, both named.
    //   `nic_wan`   it would work and change nothing, which is worse than refusing it.
    nic: T("This node hasn't said which of its network cards have a gateway yet. Update the node, and a card that has one can be used as an exit."),
    nic_nogw: T("This node reports no gateway for {v1}, so there's no way off the box through it. Give it a default route on the node, or set the gateway on the exit under Settings → Network.", { v1: value }),
    nic_wan: T("That's already where this node's traffic leaves, so choosing it would change nothing — and it would report no traffic of its own. Leave the outbound interface on Auto instead."),
});

/** The sentence for one refusal code, or "" when there is nothing useful to say about it. */
export const exitRefusalText = (code, device) =>
  (code ? (exitRefusalSentences(device || "")[String(code)] || "") : "");

/* The exit-device control: the devices this node reports it dials out on, plus Custom… for everything else.
   BOTH halves are load-bearing and neither replaces the other (plan §11.3).

   The dropdown is the discoverable path — no typing, no typos, and it shows the operator that the panel
   knows what is on the box. But it can only ever offer what the node classified and the last sync carried,
   and on this fleet that was measured at ZERO correct entries before the discovery work: a device that
   exists only while a service is up, or was created ten seconds ago, is reachable by typing and by nothing
   else. Typing is also the operator's CONSENT, which is the thing a curated list can never obtain — and
   consent is exactly what `wg-wdtt-exit`, the surprise this whole feature began from, never got. */
export function ExitDevicePick({ node, value, onChange, iface, disabled, placeholder, onVerdict }) {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const cands = nrec.exit_candidates || [];
  const offer = cands.filter(c => c && c.offerable).map(c => c.name);
  const valIsCustom = !!value && !offer.includes(value);
  const [custom, setCustom] = useState(valIsCustom);
  const showCustom = custom || valIsCustom;
  const sel = showCustom ? "__custom__" : (value || "");
  const st = useExitDeviceOnNode(node, showCustom ? value : "", iface);
  // Only `bad` warns. Everything else is either fine or something we cannot honestly claim.
  const WHY = () => exitRefusalSentences(value);
  const msg = st.state !== "bad" ? ""
    : (WHY()[st.why] || T("This node doesn't report a device by that name."));
  // The verdict, offered UPWARD for a caller that has a Save button to block — the exits list does, and the
  // alternative was a second copy of this grammar in the settings screen, which is the one thing §11.3 is
  // about. Reported from an effect on the resolved message, so it fires on change rather than every render,
  // and clears on unmount: a removed row must not keep a Save disabled for a device that is no longer there.
  useEffect(() => { if (onVerdict) onVerdict(msg); return () => { if (onVerdict) onVerdict(""); }; }, [msg]);
  return html`<${Fragment}>
    <${Dropdown} value=${sel} onChange=${v => { if (v === "__custom__") setCustom(true); else { setCustom(false); onChange(v); } }}
      disabled=${disabled} options=${[
        // THE NULL CHOICE ALWAYS HAS A LABEL. With offers present there was no `""` option at all, so a
        // control whose value is blank rendered as a bare caret with nothing beside it — invisible until
        // the exits list started every new row that way. The two blank states are different facts and say
        // different things: "this node reported none" is about the NODE, "pick one" is about this field.
        ...(offer.length ? (value ? [] : [{ value: "", label: T("val|Choose a device…") }])
                         : [{ value: "", label: T("val|No device reported") }]),
        ...offer.map(n => ({ value: n, label: n })),
        { value: "__custom__", label: T("Use custom…") }]}/>
    ${showCustom ? html`<input class="ipk-custom" placeholder=${placeholder || T("Device name — e.g. wgcf")}
        value=${value || ""} onInput=${e => onChange(e.target.value)} disabled=${disabled}
        spellcheck="false" autocomplete="off"/>` : null}
    ${msg ? html`<div class="hint err">${msg}</div>` : null}
    ${/* WHY the list is empty, because "No device reported" alone reads as a broken panel. It is usually
          true and unremarkable: the picker only offers devices this box DIALS OUT on (a host address plus a
          peer carrying a default route), and a node that only SERVES clients has none. Measured across the
          real fleet: every wg/awg device on every node was a server. Not shown once the operator is typing
          — at that point the four-state verdict above is the useful sentence. */""}
    ${!offer.length && !showCustom
      ? html`<div class="hint">${T("This node isn't dialling out anywhere yet, so there's nothing to offer. Register with WARP or paste a profile instead — or type a device name if you run one.")}</div>` : null}
    ${/* What existence does NOT answer, each said separately and only when we actually know it (§11.4).
          A device can be present and down; and "will it come back after a reboot" is a different claim
          from "is it here now" — `boot_persist` is TRI-STATE and null means this host does not start
          interfaces from units at all, where any answer would be an invention. */""}
    ${st.state === "ok" && st.up === false
      ? html`<div class="hint">${T("This device exists but is down right now — traffic will fall through until it comes back.")}</div>` : null}
    ${st.state === "ok" && st.bootPersist === false
      ? html`<div class="hint">${T("This device isn't set to come back after a reboot.")}</div>` : null}
  <//>`;
}

export function NodeIpPick({ ips, value, onChange, auto, customPlaceholder, disabled }) {
  // A WILDCARD bind is not an address you choose off a list — it is the deliberate "listen on everything",
  // and the operator who typed it should see it back where they typed it. Keeping it out of the options
  // makes `valIsCustom` below true for it, so the picker opens on Custom with the value in the box instead
  // of silently resolving to the node's detected address (which is a DIFFERENT bind).
  const pub = (ips || []).filter(ip => !isPrivIp(ip) && !["0.0.0.0", "::", "*"].includes(ip));
  const valIsCustom = !!value && !pub.includes(value);
  const [custom, setCustom] = useState(valIsCustom);
  const sel = (custom || valIsCustom) ? "__custom__" : (value || "");
  const onSel = v => { if (v === "__custom__") setCustom(true); else { setCustom(false); onChange(v); } };
  return html`<${Fragment}>
    <${Dropdown} value=${sel} onChange=${onSel} disabled=${disabled} options=${[
      { value: "", label: auto },
      ...pub.map(ip => ({ value: ip, label: ip })),
      { value: "__custom__", label: T("Use custom…") }]}/>
    ${sel === "__custom__" ? html`<input class="ipk-custom" placeholder=${customPlaceholder || T("Custom IP — e.g. 203.0.113.5")} value=${value || ""} onInput=${e => onChange(e.target.value)} disabled=${disabled} spellcheck="false" autocomplete="off"/>` : null}
  </${Fragment}>`;
}

/** THE SOURCE TRAFFIC LEAVES A DEVICE EXIT AS — a combobox: a dropdown whose face becomes a text field when
 *  the operator picks "custom", with the caret beside it opening the same list so "back to Auto" is one
 *  click. Built by OVERLAYING the input on the dropdown's own trigger rather than by teaching `Dropdown` a
 *  second face, so the popup keeps its width, keyboard handling, portal and outside-click logic — an
 *  <input> cannot live inside a <button> anyway, and the caret is what stays exposed.
 *
 *  Separate from `NodeIpPick`, which asks the same KIND of question, for two reasons that are not cosmetic:
 *    the LIST     `NodeIpPick` offers the node's own PUBLIC addresses and filters private ones out. A device
 *                 exit's source is an address ON THAT DEVICE, and those are private almost by definition —
 *                 10.66.0.2, 172.16.0.2. That picker would filter away the only value this one can offer.
 *    the DEFAULT  there, blank means "let the kernel choose out the WAN". Here it means MASQUERADE out THIS
 *                 device, whose answer we can usually name — so the option is labelled with the address the
 *                 node reported, and degrades to a bare "Auto" only where we have nothing to name.
 *
 *  ⚠️ THE DEFAULT STORES "", NEVER THE ADDRESS IT IS LABELLED WITH. Writing the address in would freeze it:
 *  the device renumbers, the stored source stops being local, and SNAT to a non-local source drops every
 *  packet — silently, because the row would still show the value the operator picked. "" keeps it a live
 *  question the node re-answers each sync, which is what "default" has to mean to be safe. For the same
 *  reason there is no third option beside Auto and Custom: two entries that produce identical packets today
 *  and differ only after a renumber are one delayed outage wearing a choice.
 *
 *  `onCommit` is for callers that WRITE THROUGH instead of drafting. An exit's fields are saved the moment
 *  they change, and a text input on that path would POST once per character — so typing is `onChange`
 *  (local) and `onCommit` fires on blur, Enter, or a dropdown change, the three moments the operator has
 *  finished speaking. Callers that draft (the grid, `ExitFields`) pass only `onChange`. */
/** What the exit-source control shows: its rows, and which one is selected. PURE, and exported for that
 *  reason — the component around it uses three hooks, so it cannot be called outside a render, and the part
 *  worth gating is this: which addresses are offered and whether a stored value lands on a row or in the
 *  free-text box.
 *
 *  ⚠️ A KNOWN ADDRESS IS A ROW, NOT "custom". `addrs` are the addresses the node reports on this exit's own
 *  device — offered for a NETWORK CARD, where the panel can see them (see `cardAddrs`), and empty for an
 *  adopted tunnel, where it cannot. Derived from the VALUE rather than from state, so an address that
 *  becomes known on a later poll stops rendering as a hand-typed string under the operator. */
export function exitEgressState(discovered, addrs, value, custom) {
  const val = String(value || "").trim();
  const known = (addrs || []).includes(val);
  return { val, known,
    sel: known ? val : ((custom || val) ? "__custom__" : ""),
    options: [{ value: "", label: discovered ? T("Auto ({v1})", { v1: discovered }) : T("val|Auto") },
              ...(addrs || []).map(a => ({ value: a, label: a })),
              { value: "__custom__", label: T("Use custom…") }] };
}

export function ExitEgressPick({ discovered, value, onChange, onCommit, disabled, addrs }) {
  const [custom, setCustom] = useState(!!String(value || "").trim());
  const { val, sel, options } = exitEgressState(discovered, addrs, value, custom);
  const done = v => { if (onCommit) onCommit(v); };
  // ⚠️ CHOOSING "custom" HAS TO PUT THE CARET IN THE FIELD, and neither `autofocus` nor hoping does it.
  // `autofocus` is honoured on parse, not on a node inserted later; and `Dropdown.close(true)` deliberately
  // focuses its own trigger on the way out, so the field appears while the BUTTON holds focus and every
  // keystroke is swallowed as type-ahead. Measured: ten characters typed, nothing in the box. An effect
  // runs after the DOM commit, i.e. after that refocus, so it wins — and only on the TRANSITION, or it
  // would grab the caret on page load for every exit that already has a source, and in the grid it would
  // fight over eight rows at once.
  const inRef = useRef(null), grab = useRef(false);
  useEffect(() => { if (grab.current && inRef.current) { grab.current = false; inRef.current.focus(); } }, [custom]);
  const onSel = v => { if (v === "__custom__") { grab.current = true; setCustom(true); }
                       else { setCustom(false); onChange(v); done(v); } };   // "" clears, an address pins it
  const dd = html`<${Dropdown} value=${sel} onChange=${onSel} disabled=${disabled} options=${options}/>`;
  if (sel !== "__custom__") return dd;
  return html`<span class="ipk-combo">${dd}
    <input class="ipk-over mono" value=${val} ref=${inRef}
      placeholder=${T("e.g. 203.0.113.5")} onInput=${e => onChange(e.target.value)}
      onBlur=${e => done(e.target.value)}
      onKeyDown=${e => { if (e.key === "Enter") { e.preventDefault(); done(e.target.value); } }}
      disabled=${disabled} spellcheck="false" autocomplete="off"/>
  </span>`;
}

// interface op flashes — the iface twins of the turn* maps, read by the node cards
export const ifaceReady = {};         // "node|iface"   -> expiry ts for the green "ready" flash (5s after an interface comes up)
export const ifaceWasBusy = {};       // "node|iface"   -> was it pending/creating last render
export const ifaceFlash = {};         // "node|iface"   -> expiry ts for a ONE-SHOT highlight: an interface that
                                      // has just arrived somewhere in a grid of a dozen, so the eye can find it
export const adoptSeen = new Set();   // "node|<proc at>" -> that outcome has already armed its flash

// A label-less pair of colour pickers — DARK then LIGHT — for one themed colour. Hovering a swatch pops a preview
// of `sample(colour)` on that mode's real backdrop, so you see how it reads in that theme before committing. `val`
// is {dark,light} (a legacy string is accepted and shown for both); onChange receives the whole updated object.
export function ThemedSwatch({ val, onChange, sample, title }) {
  const v = (val && typeof val === "object") ? val : { dark: val || "", light: val || "" };
  const cell = mode => html`<span class="tsw">
    <input type="color" class="tf-color" value=${v[mode]}
      title=${(title ? title + " · " : "") + (mode === "dark" ? T("Dark theme") : T("Light theme"))}
      onInput=${e => onChange({ ...v, [mode]: e.target.value })}/>
    ${/* the CLASS keeps the raw mode (it selects the backdrop); only the caption is spelled out, and as
          two literal keys rather than T(mode) so the extractor can see them */""}
    <span class=${"tsw-bub tsw-" + mode}>${sample(v[mode], mode)}
      <span class="tsw-cap">${mode === "dark" ? T("theme|dark") : T("theme|light")}</span></span>
  </span>`;
  return html`<span class="tswrow">${cell("dark")}${cell("light")}</span>`;
}

// A type-to-filter user picker (the "assign to" control for unassigned peers).
// Anchored-dropdown positioning: a fixed-position list at the trigger's rect so it escapes a grid/table's
// overflow:hidden (and any stacking context) — the list is PORTALED to <body>. Returns refs + pos; the
// caller renders <Portal> with the list and wires close-on-outside via the returned handlers.
export function useAnchoredList(open, setOpen, deps) {
  const wrapRef = useRef(null), listRef = useRef(null);
  const [pos, setPos] = useState(null);
  const place = () => { const el = wrapRef.current; if (!el) return; const r = el.getBoundingClientRect();
    setPos({ left: Math.round(r.left), top: Math.round(r.bottom + 4), width: Math.round(r.width) }); };
  useEffect(() => {
    if (!open) { setPos(null); return; }
    place();
    const onMove = () => place();
    const onDoc = e => { const t = e.target;   // close when the click is outside BOTH the input and the portaled list
      if (!((wrapRef.current && wrapRef.current.contains(t)) || (listRef.current && listRef.current.contains(t)))) setOpen(false); };
    window.addEventListener("scroll", onMove, true); window.addEventListener("resize", onMove);
    document.addEventListener("pointerdown", onDoc, true);
    return () => { window.removeEventListener("scroll", onMove, true); window.removeEventListener("resize", onMove); document.removeEventListener("pointerdown", onDoc, true); };
  }, [open, ...(deps || [])]);
  return { wrapRef, listRef, pos, popStyle: pos ? ("left:" + pos.left + "px;top:" + pos.top + "px;min-width:" + pos.width + "px") : "" };
}

// ── theme appliers: they read Store and paint the document, so they sit above theme.js ──
// Drive EVERY `.tf-<fork>` element (the .tg-turn tags + .iftype.turn badges scattered across the SPA) from the
// picker override — those use a static CSS class, so without this the colour picker would only reach the handful of
// inline-styled sites. One injected <style> keeps the whole app in sync with turn_fork_colors after each poll.
export function applyForkColors() {
  let el = document.getElementById("tf-colors");
  if (!el) { el = document.createElement("style"); el.id = "tf-colors"; (document.head || document.documentElement).appendChild(el); }
  // RAW-IP is a qWDTT capability, so its tag/port take the qWDTT fork's colour — including whatever the
  // operator picked for it in Settings. One rule, so every RAW mark tracks that fork instead of a hardcoded hue.
  const raw = turnColor("qwdtt") || "#FACC15";
  el.textContent = turnForkList().map(f => ".tf-" + f.id + "{--tfc:" + turnColor(f.id) + "}").join("")
    + ".tg-raw{color:" + raw + ";background:color-mix(in srgb," + raw + " 15%,transparent)}"
    + ".rawport{color:" + raw + "}";
}
// ---- palette overrides (Panel settings → Interfaces / Display) ----
// Interface protocol colours (wg / awg), peer-health colours (blocked / faulty) and the brand/theme colour
// are all operator-tunable. A Panel-settings override wins over these built-in defaults; nothing is hardcoded
// at the render sites — the wg/awg/blocked/faulty CSS classes and the --brand custom property are driven from
// here via applyThemeColors() after every poll, exactly like applyForkColors() does for the turn tags.
// Every operator-tunable colour carries a value PER light/dark mode ({dark,light}); the active mode's value is
// resolved by pickThemed(). Nothing is hardcoded at the render sites — the wg/awg CSS classes and the --brand
// property are injected by applyThemeColors() after every poll, exactly like applyForkColors() does for the tags.
// A mesh link's type ("wg" | "2.0" | "3.1", absent = 2.0) as the operator reads it, and in its protocol's own (tunable)
// colour — Settings → Mesh and the node page's connection cards say it the same way.
export const meshGenLabel = g => ({ wg: "WG", "2.0": "AWG 2.0", "3.1": "AWG 3.1" })[g || "2.0"] || g;   // i18n-keys: protocol names, the same in every language
export const meshGenColor = g => ifaceColor(g === "wg" ? "wg" : g === "3.1" ? "awg3" : "awg");
export function ifaceColor(type) {
  const t = (type || "").toLowerCase();
  const ov = (Store.panelSettings && Store.panelSettings.iface_colors) || {};
  const k = t === "awg" ? "awg" : t === "awg3" ? "awg3" : t === "wdtt" ? "wdtt" : t === "csqtt" ? "csqtt" : "wg";   // WDTT + csqtt (keyless proxy targets) are operator-tunable too
  return pickThemed(ov[k], IFACE_COLOR_DEFAULTS[k].dark, IFACE_COLOR_DEFAULTS[k].light);
}
// perceived brightness (0–1) of a #rrggbb / #rgb colour — used to pick a contrasting ink for text on the brand.
// the brand accent for the ACTIVE light/dark mode — each mode has its own picker (else its built-in default).
export function themeColor() {
  const ps = Store.panelSettings || {};
  return resolvedTheme() === "light" ? (ps.theme_color_light || THEME_COLOR_LIGHT_DEFAULT)
                                     : (ps.theme_color || THEME_COLOR_DEFAULT);
}
// Drive the whole palette from the picker overrides: set --brand (and its lighter/chart siblings) on <html> so
// every var(--brand) site follows the theme colour, and inject one <style> overriding the static wg/awg/blocked/
// faulty classes (they don't read a custom property, so like the turn tags they need an explicit rule).
let _themeSig = null;
export function applyThemeColors() {
  const theme = themeColor(), wg = ifaceColor("wg"), awg = ifaceColor("awg"), awg3 = ifaceColor("awg3"), wdtt = ifaceColor("wdtt"), csqtt = ifaceColor("csqtt");
  const sig = [resolvedTheme(), theme, wg, awg, awg3, wdtt, csqtt].join("|");
  if (sig === _themeSig) return;   // nothing changed since last poll → skip the DOM write
  _themeSig = sig;
  const de = document.documentElement, cm = (c, p, m) => "color-mix(in srgb, " + c + " " + p + "%, " + m + ")";
  const brand = clampBrand(theme, resolvedTheme() === "light");   // legible against the active background
  de.style.setProperty("--brand", brand);
  de.style.setProperty("--brand-2", cm(brand, 70, "#fff"));   // the lighter brand accent
  de.style.setProperty("--tp-rx", brand);                      // throughput chart "down" series tracks the theme
  de.style.setProperty("--awg3", awg3);                        // an AmneziaWG 3.1 interface's badges, switch and caption (app.css var(--awg3))
  // text sitting ON the brand colour (primary buttons) must contrast with whatever colour was applied — dark ink on a
  // light brand, light ink on a dark one — so a dark theme colour doesn't make the button label invisible.
  de.style.setProperty("--brand-ink", hexLum(brand) > 0.55 ? "#04232A" : "#EAFBFF");
  let el = document.getElementById("theme-colors");
  if (!el) { el = document.createElement("style"); el.id = "theme-colors"; (document.head || document.documentElement).appendChild(el); }
  el.textContent =
    ".iftype.wg,.tg-wg{background:" + cm(wg, 14, "transparent") + ";color:" + wg + "}" +
    ".iftype.awg,.tg-awg{background:" + cm(awg, 15, "transparent") + ";color:" + awg + "}" +
    ".iftype.wdtt,.tg-wdtt{background:" + cm(wdtt, 15, "transparent") + ";color:" + wdtt + "}" +
    ".iftype.csqtt,.tg-csqtt{background:" + cm(csqtt, 15, "transparent") + ";color:" + csqtt + "}" +
    // the create-interface Protocol chips track the SAME configured type colours (selected state only)
    ".chip.c-wg.on{color:" + wg + ";border-color:" + wg + ";background:" + cm(wg, 15, "transparent") + "}" +
    ".chip.c-awg.on{color:" + awg + ";border-color:" + awg + ";background:" + cm(awg, 15, "transparent") + "}" +
    ".chip.c-wdtt.on{color:" + wdtt + ";border-color:" + wdtt + ";background:" + cm(wdtt, 15, "transparent") + "}" +
    ".chip.c-csqtt.on{color:" + csqtt + ";border-color:" + csqtt + ";background:" + cm(csqtt, 15, "transparent") + "}";
  applyFavicon(theme);
}
// Rebuild the browser-tab favicon (the indicator-LED mark) in the ACTIVE mode's accent colour, with a
// mode-matched centre so it reads on either tab background. Regenerated whenever the theme colour or mode
// changes (called from applyThemeColors, which fires exactly on those changes).
export function applyFavicon(accent) {
  const centre = resolvedTheme() === "light" ? "#FFFFFF" : "#0A0E15";
  const svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
    + "<rect width='32' height='32' rx='8' fill='" + accent + "'/>"
    + "<circle cx='16' cy='14.5' r='5.5' fill='" + centre + "'/></svg>";
  let link = document.querySelector("link[rel~='icon']");
  if (!link) { link = document.createElement("link"); link.rel = "icon"; (document.head || document.documentElement).appendChild(link); }
  link.setAttribute("href", "data:image/svg+xml," + encodeURIComponent(svg));
}
// ---- light / dark / auto ----
// The header switch cycles auto → light → dark. "auto" follows the OS. The resolved mode drives
// <html data-theme>, which flips the structural palette (app.css :root[data-theme=light]); the brand
// accent is then re-injected per mode by applyThemeColors(). Persisted in localStorage so it survives reloads;
// an inline <head> script in index.html sets data-theme before first paint so there's no dark→light flash.
export function applyThemeMode() {
  document.documentElement.dataset.theme = resolvedTheme();
  // The phone's status bar follows the panel's theme, not the system's (MOBILE-PLAN hook 7; index.html sets it at load).
  const tc = document.querySelector('meta[name="theme-color"]'); if (tc) tc.content = resolvedTheme() === "light" ? "#FFFFFF" : "#10151E";
  _themeSig = null;            // force the accent injection to re-pick this mode's brand colour
  applyThemeColors();
  applyForkColors();           // turn-fork tints are per-mode too
}
export function setThemeMode(mode) { try { localStorage.setItem("swg-theme", mode); } catch (_) {} applyThemeMode(); const b = document.getElementById("theme-btn"); if (b) paintThemeBtn(b); }
export function cycleThemeMode() { const i = THEME_MODES.indexOf(themeMode()); setThemeMode(THEME_MODES[(i + 1) % THEME_MODES.length]); }
export const THEME_ICON = {   // inline SVGs — the button shows the CURRENT mode. auto = the "contrast" glyph (a circle with one
  // half filled), the widely-used convention (GitHub et al.) for "follows the system" — clearer than a monitor.
  light: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>`,
  dark: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>`,
  auto: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" stroke="none"/></svg>`,
};
// The language switch: a two-letter code, cycling through the available languages. Deliberately a plain
// cycle rather than a dropdown — with two languages a menu is more chrome than choice, and setLang()
// reloads anyway (every module reads T() at render time, so there is nothing to re-render in place).
export function paintLangBtn(b) {
  if (!b) return;
  // The button shows the language you SWITCH TO, not the one you are in: in English it reads «РУ», in
  // Russian "EN". A control that names the current state leaves you guessing what pressing it does.
  const next = nextLang();
  const row = LANGS.find(([c]) => c === next) || [];
  b.textContent = row[2] || next.toUpperCase();
  b.title = T("Switch to {name}", { name: row[1] || next });
  b.setAttribute("aria-label", b.title);
}
export function cycleLang() {
  const codes = LANGS.map(([c]) => c);
  setLang(codes[(codes.indexOf(lang()) + 1) % codes.length]);
}

export function paintThemeBtn(b) {
  const m = themeMode();
  b.innerHTML = THEME_ICON[m];
  b.title = m === "auto" ? T("Theme: Auto (follows your system) — click for Light")
    : m === "light" ? T("Theme: Light — click for Dark") : T("Theme: Dark — click for Auto");
}

export function StoreOffBanner() {
  if (Store.storeConfigs) return null;
  // A declaratively-managed panel owns fleet.json through its configuration — a `sed` on it would not
  // survive the next rebuild, and the file may be read-only. Point at the module option instead, the
  // same way the Update and Access hints do. `declarative` is the panel's OWN flag (not a node's).
  const declarative = !!(Store.env && Store.env.declarative);
  const docker = !!(Store.env && Store.env.docker);
  const fp = (Store.env && Store.env.fleet_path) || "/etc/swg-panel/fleet.json";
  const sed = `sed -i -E 's/("store_configs":[[:space:]]*)false/\\1true/' ${fp}`;
  const cmd = declarative
    ? `services.swg-panel.storeConfigs = true;`
    : docker
    ? `docker exec swg-panel ${sed} && docker restart swg-panel`
    : `sudo ${sed} && sudo systemctl restart swg-panel-server`;
  const intro = declarative
    ? T("This panel is managed declaratively, so its config-storage setting comes from its configuration. Set this and rebuild (existing devices then need a one-time Rotate-keys to capture a config):")
    : T("Client configs (with their private keys) aren't kept on the panel, so QR codes and downloads only work right after a device is created — existing devices can't be re-shared. Run this on the {host} to enable it (existing devices then need a one-time Rotate-keys to capture a config):",
        { host: docker ? T("Docker host") : T("panel host") });
  return html`<div class="banner warn"><${Ic} i="warn"/><div class="banner-body">
    <b>${T("Config storage is off.")}</b> ${intro}
    <div class="cmdrow"><div class=${"tokenbox" + (declarative ? " block" : "")}>${cmd}</div><button class="copyaction" onClick=${() => copy(cmd, T("Command copied"))}><${Ic} i="copy"/> ${T("Copy")}</button></div>
  </div></div>`;
}

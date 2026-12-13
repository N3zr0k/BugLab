# Changelog

## 0.1.61-beta.1
- Retail: the capture no longer touches secret string values (taint protection of 12.x), so chat lines or call arguments that are secret are skipped. A failure inside the capture hook can no longer reach the code that printed the line.

## 0.1.60-beta.1
- Window: the minimize button of the main window (and its beetle) is removed again; only the chat window minimizes to the beetle.

## 0.1.59-beta.1
- Chat: after /reload the minimized state is restored more persistently (retries up to 8 s after login; re-minimizes if the game maximizes the window by itself). If the beetle is already shown but the window is visible too, the window is hidden again. A failure is logged as a warning in the Console.

## 0.1.58-beta.1
- Chat: fixed the minimized beetle position and the minimized state after /reload (see BUGFIX.md).

## 0.1.57-beta.1
- Chat: a minimized BugLab chat window stays minimized after /reload, and the beetle remembers where you put it (saved in the profile).

## 0.1.56-beta.1
- Chat: while the BugLab chat window is minimized, the beetle pulses when a new line is recorded, until the window is restored.
- Capture: BugLab now collects messages from outside the API (new `Core/Integrations/Capture.lua`, options under General). Lua errors with call stack and blocked actions (taint) come through BugGrabber's callback, or an own error handler without BugGrabber.
- Capture: lines of the default chat frame (e.g. `print`) are added to the Console when they match a filter. Filters are editable, one per line (default `debug`, case-insensitive; `lua:` pattern; `-` excludes). Lines that already came through the API are not recorded twice; BugLab's own chat lines go through `BugLab:ChatPrint` and are skipped.
- Capture: adapters read the debug method of other addons (`Table:method [LEVEL]`, or `BugLab:HookLogger`).

## 0.1.55-beta.1
- Chat: a minimized BugLab chat window shows only the beetle instead of the Blizzard title bar; a click on the beetle restores the window.

## 0.1.54-beta.1
- Window: new minimize button next to the gear. The window then shrinks to just the beetle icon; a click on the beetle restores it. The beetle can be dragged, its position and the minimized state are saved in the profile.

## 0.1.53-beta.1
- CI: the CurseForge game versions are read from the TOC `## Interface:` line (120105 becomes 12.1.5) and resolved to IDs through the CurseForge API. The repository variable `CURSEFORGE_GAME_VERSION_ID` is now optional and only overrides the detection.

## 0.1.52-beta.1
- Retail: the resize grip sits lower (8 units) and 2 units further right so it lies in the bottom-right corner of the frame.

## 0.1.51-beta.1
- Retail: the side tabs on the right are moved 11 units left so they touch the window frame, and the window background reaches down to the bottom frame edge (8 units lower). Only applied when `BugLab.isRetail`; Forever is unchanged.

## 0.1.50-beta.1
- Retail: the window logo sits centered in the portrait ring and the left frame edge is moved 8 units right so it lines up with the body (values measured from a Retail screenshot; only applied when `BugLab.isRetail`).
- Chat: the BugLab chat window can be moved again. It is unlocked when it is created or detached, and it can also be dragged by its own tabs (BugLab:Debug / BugLab:Probes) and the beetle; the position is saved. A click on them works as before.

## 0.1.49-beta.1
- Retail: TOC `## Interface: 120105, 16001` (Retail and Forever from one package). New `BugLab.isRetail` (detected from `WOW_PROJECT_ID`). Under Retail the option "Change Blizzard elements in the Inspector" is off by default (more protected frames, Edit Mode taint). Untested on Retail so far.
- CI: `CURSEFORGE_GAME_VERSION_ID` may hold several IDs separated by commas, so one upload covers Forever and Retail.
- Options: while debug output is on, a "Delete everything" button appears under Debug. After confirmation it deletes the whole Console and Probe history.

## 0.1.48-beta.2
- README: module table and description brought up to date (all modules, commands, options, section for addon developers).
- Tests: the version display test accepts alpha, beta and rc.

## 0.1.48-beta.1
- Code: luacheck warning W311 fixed in Log.lua (unused initial value of `inner`).

## 0.1.47-alpha.1
- Inspector: Blizzard UI elements (micro menu, bag icons ...) can now be moved and resized like your own frames, so the "Changes" view gives the right position and size code. New option "Change Blizzard elements in the Inspector" (on by default; switch it off if actions get blocked). Protected elements stay locked in combat; changes last until /reload.

## 0.1.46-alpha.1
- Database: BugLab records new global tables at each ADDON_LOADED. They count as saved variables of the addon that just loaded, even with unrelated names. Works for addons that load after BugLab; earlier ones still use the name search.
- Database: add a variable by hand (field "Variable name" + "Add", "Remove" for the selected manually added variable). The client does not reveal `## SavedVariables` names, so BugLab remembers them per addon. The dropdown has a submenu "All addons" for addons without a found variable.
- Database: the fallback search finds every global data table whose name starts with the addon name (GlimpseDB, GlimpseCharDB, Glimpse_Areas ...), not only names with DB/Settings endings. The addon object itself, frames, mixins, templates, locales and empty tables are skipped.

## 0.1.45-alpha.1
- Database: the fallback search no longer lists the addon's own object (a global named exactly like the addon); only names with a data ending are guessed.
- Database: only plain data is shown: functions, userdata and frames are hidden (also in counters, search and the Lua text).
- Lua syntax highlighting (`BugLab:HighlightLua`) in the Database detail, the Inspector code popup and the Texture editor code: colors taken from the editor theme Sven provided (local, other keywords, strings, numbers, comments, nil/true/false, calls and globals, table fields, function names, braces). Clicking the field (to select and copy) shows the plain text without color codes; it is colored again when the field loses focus.
- Window: the Database tab icon is 46x46 (the other tabs stay at 50x50).
- Database: vertical split: the tree on the left, the selected entry as Lua text on the right (about 42 % of the width) with a divider line.

## 0.1.44-alpha.1
- Documentation: icon image for the Database module added to documentation/assets.
- Console API: addons can pass their own style (`BugLab:GetLogger(name, { name, nameColor, colors, levelColors })` or `log:SetStyle`): name in the addon's own spelling and color, palette for separated values and level colors. Without it BugLab's colors apply. Documented in CONSOLE_API.md and the prompt.
- License changed from MIT to All Rights Reserved (LICENSE, TOC, README); bundled libraries keep their own licenses.
- Database: if the client does not report an addon's `## SavedVariables` from the TOC, BugLab now finds global tables named like the addon plus a common ending (DB, Settings, Saved, Options, Config, Data ...); frames are skipped. Addon info given as a table is handled too.

## 0.1.43-alpha.1
- New module Database (read only): shows the saved variables of loaded addons (names from the TOC) as an expandable tree with key, type and value. Search over keys and values, "Refresh" button, and the selected entry with all sub-branches as Lua text to copy. Shows the state in memory; the file is written on /reload or logout.

## 0.1.42-alpha.1
- Window: the BugSack icon turns red immediately: while the window is open BugLab also checks the error count every quarter second, in addition to BugGrabber's callbacks.
- Probe: a parameter of type `color` gets a color swatch in front of the field; a click opens the game's color picker and writes the hex value (rrggbb) into the field.

## 0.1.41-alpha.1
- Chat: with Prat loaded, the beetle and the two log tabs move 30 px to the left (instead of 15).

## 0.1.40-alpha.1
- Chat: with Prat loaded, the beetle and the two log tabs move 15 px to the left.

## 0.1.39-alpha.1
- Chat: with Prat loaded, BugLab leaves out its own time in the chat window (Prat already adds one); the history in the BugLab window still shows it.
- Colored values: colors already in the text (blue values) are removed first, so every section really gets its own color.

## 0.1.38-alpha.1
- Fix: the separator `|` of colored values showed a stray `|r` (the pipe is now escaped as `||`).

## 0.1.37-alpha.1
- Chat: the default chat font size is 12 (was 14) for both logs.
- Colored values use the palette of a data grid (blue, green, yellow, purple, teal, orange, red; red last so ordinary values don't look like errors).

## 0.1.36-alpha.1
- Console, chat and history: values separated by `|` or `;` are colored in turn (blue, green, orange, purple, teal) so they are easy to tell apart; the heading before the first colon of a section is shown in a lighter tone of that color. Error and Fatal lines keep their red.
- Options: chat font size of the BugLab chat window, separately for the debug log and the probe log (8 to 24, default 14). It only changes the BugLab window; the size applies while that log is shown.

## 0.1.35-alpha.1
- Chat: the BugLab window is detached from the general chat whenever it is docked (warning with details in the debug log if that fails); the old window `BugLab:Probes` is closed/hidden, the window and its tab are renamed to "BugLab", and the two BugLab tabs sit at the top right next to the beetle instead of over the game's own tab.

## 0.1.34-alpha.1
- Chat: BugLab has its own detached chat window "BugLab" (created after login, detached from the general chat whenever it is docked) with two tabs, `BugLab:Debug` and `BugLab:Probes`, which BugLab switches itself (today's lines of the chosen log are shown); the old windows of earlier versions are renamed (tab text too) or closed/hidden; the two tabs sit at the top right next to the beetle so they don't overlap the game's own tab. If the game refuses to create the window, a warning appears in the debug log.
- Probe: a once-probe that ran through successfully shows a green check next to "Run" for 10 seconds.

## 0.1.33-alpha.1
- Window: the BugSack icon is permanently red while Lua errors exist (brighter red on hover), instead of gray.
- Probe API: new `mode = "once"` for probes that only run once; they get a single "Run" button instead of Start/Stop. The default `mode = "toggle"` keeps Start and Stop. BugLab's own "Hello Lua error" probe is a once-probe.

## 0.1.32-alpha.1
- BugSack: deleting via right-click now uses BugSack's own reset routine and refreshes its icon, then re-reads the icon and error count a moment later (fix: icon stayed red).

## 0.1.31-alpha.1
- Probe: BugLab's own probe "Hello Lua error" (`/buglab probe BugLab lua-error [text]`) raises an artificial, harmless Lua error for testing BugSack. Because of it the Probe tab is always visible; a trailing text parameter takes the rest of the command line.
- Window: the BugSack icon is red while BugSack holds errors (original colors on hover); it updates when an error is caught or the list is cleared.
- Window: right-click on the BugSack icon deletes all BugSack entries (BugGrabber reset, logged as Info); left-click still opens BugSack.
- Console: the switch between debug log and probe log is a dropdown ("Log") at the start of the filter row, before the source.

## 0.1.30-alpha.1
- New Probe API: addons register tests with `BugLab:RegisterProbe(addon, key, { title, desc, params, run, stop })`; BugLab provides the Probe tab (appears only when a probe is registered; pick addon, set parameters, start/stop), the command `/buglab probe`, and a long-term probe log.
- Console: switch between the debug log and the probe log (same filters, search and delete dialog).
- Chat: two chat tabs `BugLab:Debug` and `BugLab:Probes` (see 0.1.34).
- `BugLab:GetHistory/ClearHistory/PruneHistory/GetLogSources` take an optional kind (`"probe"`).
- Docs: `documentation/PROBE_API.md` with a prompt for other addons.

## 0.1.29-alpha.1
- Console: the warning in the delete dialog is red and bold (thick outline) with a warning icon in front.

## 0.1.28-alpha.1
- BugLab announces itself once per session with a debug line (version, debug state), like other addons do.
- Docs: `documentation/CONSOLE_API_PROMPT.md`, a text prompt to hand to other addons.
- Console API: `log:Announce({ version, debug })` lets an addon register once per session with a debug line showing its version and debug state.

## 0.1.27-alpha.1
- Console: the "Clear" button is an icon (red delete button); it opens a confirmation dialog with a choice between only the selected source or all sources and a "Delete now" button. `BugLab:ClearHistory(source)` deletes a single source.
- Docs: `documentation/CONSOLE_API.md`.

## 0.1.26-alpha.1
- Window: resize grip sits at the bottom right corner (-2, -4).
- Texture editor: content scrolls inside the page (fields and code no longer overlap on small windows).
- Gallery: the word "Search" is a placeholder inside the search field.
- Console: the reload message shows the full source {BugLab:Core}.
- Texture editor: the mask path field has a tooltip with an example.

## 0.1.25-alpha.1
- New module Gallery (own tab): thumbnail view of atlases (client list or those used in the UI) with search, adjustable thumbnail size, selection with copyable Lua snippet and "Open in texture editor".
- Inspector: sub-points are tabs (Details | Texture editor).
- Inspector texture editor: large source view with a draggable crop rectangle (corners/move) or numeric fields, output size, zoom, offset, mask (none/circle/custom path with size and offset), live result preview and Lua code for exactly the chosen cut-out. "In texture editor" button for selected textures.
- Inspector popup: close button (X) in the top right corner.
- Inspector: the details are a list; every value that is not fixed has its control on the right (toggle for true/false, selection for options such as blend mode or strata, input field for text, file/ID, atlas, texture coordinates, color, font, level). Covers visibility, mouse, strata, level, draw layer, texture and font string properties.
- Inspector: the mouseover effect (highlight texture of buttons) is listed and editable too; changes show up in the "Changes" code with `Button:GetHighlightTexture()`.
- Inspector page: parent, layers and children have their own row below the pick buttons.
- Window: the gear icon glows in a stronger blue on hover.
- Window: the BugSack header icon shows its original colors on hover (gray otherwise).
- Console: every reload is logged as Info ("UI reloaded", source BugLab:Core).


## 0.1.24-alpha.1
- CI: fixed all luacheck warnings (shadowed variables, unused variables).

## 0.1.23-alpha.2
- Repo: README heading is "# README.md".

## 0.1.23-alpha.1
- Chat: BugLab's own messages show the original addon name with its colors ("Bug" white, "Lab" blue) inside the braces.
- Chat: the module or extension part of the source (":Console") is gray, only the addon name stays blue.
- Repo: header images in `documentation/assets/`, header and badges (latest, last push, CI) at the top of the README, badge snippet for the CurseForge description in `documentation/curseforge/BADGES.md`.

## 0.1.22-alpha.1
- Inspector: "Changes" view (page button cycles details / Lua code / changes, popup has a toggle) shows all changes made so far as Lua code, also for several different elements; only what differs from the original.
- Inspector popup: "Pick element" button to choose a new element.
- Inspector: the popup is shown whenever the Inspector page is open and an element is selected (it closes with the page).
- Inspector popup: the Lua code of the element is shown directly (click selects all, Ctrl+C copies) and updates with every change.
- Console: filter dropdown text anchored at 8 / -7 (values taken over from the Inspector).
- Inspector: color field (hex and color picker) for textures and font strings, with reset.
- Inspector page: layer buttons (< 2/5 >) next to the pick button, like in the popup.
- Console: calendar popup "Apply" and "Cancel" buttons moved apart (-68 / +73) (value taken over from the Inspector).
- Console: calendar popup description sits 15 px below the title (value taken over from the Inspector).
- Window: minimum and default width is 850 px.
- Console: time range bar frame scaled to 1.1 (value taken over from the Inspector).

## 0.1.21-alpha.1
- Inspector popup: layer buttons (< 2/5 >, also mouse wheel) switch between the elements under the mouse of the last pick, plus a "Parent" button.
- Inspector: the blue selection frame hides while values are changed and returns 2 seconds after the last change.
- Window: header icons (gear, BugSack) are scaled to 1.25 (values taken over from the Inspector).

## 0.1.20-alpha.1
- Inspector: the hotkey and `/bl pick` now open a small popup with the edit fields (X, Y, size, alpha, scale, reset) instead of the main window, so the addon's own windows can be adjusted. "Show values" in the popup opens the Inspector page with the element.
- Console: calendar popup has a separate line for its description; time range bar uses the dropdown font.
- Console: time range bar uses exactly the font of the dropdowns (frame 30 px high).

## 0.1.19-alpha.1
- Inspector: font strings are listed before their frame when picking (no longer only reachable with the mouse wheel).
- Inspector: owner detection treats everything below a BugLab frame as BugLab (the history button showed another addon).
- Inspector: header row no longer overlaps at the minimum width ("Deselect" now follows "Parent"), "Reset" sits at the right edge, larger plus/minus buttons.
- Inspector: no selection frame for hidden objects (it was drawn at a stale position).
- Console: time range bar is taller (matches the dropdowns) and uses a larger font.

## 0.1.18-alpha.1
- Inspector: texture name (atlas or file path, resolved from the file ID when the client knows it) in the details and in the pick banner.
- Inspector: "Select nothing" button on the pick banner and a "Deselect" button on the page; the selection frame disappears as soon as the page is no longer visible (also when the window is closed).
- Inspector: Ctrl+Shift+Alt+I starts the element pick from anywhere (also while typing in BugLab input fields) and opens the Inspector with the chosen element; hint in the minimap tooltip.
- Fix: the blue selection frame stayed on screen after closing the window or leaving the Inspector tab.
- Fix: no frame was drawn around Blizzard elements such as action buttons (protected frames cannot be used as anchors). The frame is now placed from the element's screen rectangle; if that fails the status line shows why.
- Inspector: picking of Blizzard UI elements is faster and more robust (one protected call per frame, search only when the mouse moves, errors on locked frames no longer abort the search).
- Inspector: plus/minus buttons next to every value field (hold to repeat, Shift = large steps).
- Fix: Inspector showed the wrong owner (a later loaded addon) for frames created at runtime, e.g. the BugLab window. New frames are now marked as runtime frames, names starting with BugLab always belong to BugLab.

## 0.1.17-alpha.1
- Inspector module (first version): pick any element under the mouse (`/bl pick` or the button, click/Enter selects, arrow keys and mouse wheel change the layer, Esc cancels), shows size, position, anchors, strata, scripts, children, regions, textures (file/atlas, coordinates, color, blend mode) and font strings; own frames can be changed (x, y, width, height, alpha, scale, with reset), Blizzard frames are view only; "Lua code" button generates code to rebuild the frame.
- New files: `Core/Snapshot.lua` (frame owner tracking), `Core/API/Inspect.lua` (read, edit, export API), `Core/UI.lua` (shared buttons).
- Buttons use the standard texture, desaturated and tinted somewhat darker; the period bar is 2 px higher with a larger font.

## 0.1.16-alpha.1
- The beetle button of the chat window sits above the window at the top right (no longer over the text or near the copy icon).

## 0.1.15-alpha.1
- Fix: at small window widths the period bar overlapped the source dropdown. The bar and dropdowns now share the space (short values narrow first), the minimum window width is 700.
- Period bar and calendar popup use the dropdown font size (GameFontHighlightSmall).
- Calendar popup title bar matches the main window: large white title in the frame bar with a gray description below.
- Dropdowns, buttons, the filter text input and the period bar share one height (24).
- The "Clear" button keeps the standard red look and hover.
- Period bar uses the frame of the filter text input; buttons are darker gray and the standard hover texture is desaturated and tinted BugLab blue.

## 0.1.14-alpha.1
- Buttons use the standard game size (height 22, width fits the text); calendar input fields use the same height.
- Fix: calendar popup reset the first picked day when the date fields were filled by a click, so the end day could not be picked.
- Buttons use the standard game hover highlight (no full-face overlay). Calendar input fields have a button frame with a black interior.
- Calendar: today is marked with a blue frame and blue text.
- Calendar popup opens as its own window in the screen center, above everything (also chat windows), with an opaque background.
- Period quick-select bar has a black background like the dropdowns.

## 0.1.13-alpha.1
- Calendar popup: metal frame (Atlas), draggable, typed input with masks for start/end date and time (defaults 00:00 / 23:59), applied with Apply; every day selectable, mouse wheel changes month, today highlighted, range preview.

## 0.1.12-alpha.1
- Console period filter is now a quick-select bar (1h, 3h, 12h, 1d, 3d, 7d, All) plus Custom with a calendar popup for a date range; 24 hours replaced by 12 hours.
- Console source filter lists `BugLab:Console` etc. for own modules and `Addon:Module` for external sources; selecting the addon name includes all its sub-sources.
- Console filter ignores terms shorter than 3 characters.
- Log API: `BugLab:GetLogger(source)` with per-addon level and on/off, formatted values in blue (`FormatMessage`), `log:Dump()` for tables, per-source throttling (option "Throttle").
- Fix: the log shortcuts overwrote `BugLab:Debug`. See BUGFIX.md.

## 0.1.11-alpha.1
- Window: gear and BugSack buttons are flat gray icons in the title bar (blue on hover) instead of red boxes.
- BugSack integration: if BugSack is installed, an icon with the BugSack icon left of the gear opens it, the tooltip shows the saved Lua error count (`Core/Integrations/BugSack.lua`).
- Fix: error when opening the Console page (filter dropdowns). See BUGFIX.md.
- Reload hotkey (Ctrl+Shift+Alt+R) also works while an input field in the BugLab window has focus.

## 0.1.10-alpha.1
- Console buttons: lighter gray, white text, stronger blue hover glow; dropdown and input frames desaturated, blue dropdown arrow; "Copy" button removed (mark text with the mouse instead).

## 0.1.9-alpha.2
- Console history: filters as standard WoW dropdowns with tooltips, "Clear filters" button next to the text input, history text can be marked with the mouse and copied.
- GitHub Actions pipeline (`.github/workflows/ci.yml`): lint, tests, addon ZIP, GitHub release and CurseForge upload; `.luacheckrc` added.

## 0.1.9-alpha.1
- Window: gear button next to the close button (same button as background, gold gear) opens the settings.
- Log levels (Debug, Info, Warn, Error, Fatal) with colors, `BugLab:Warn()` etc. shortcuts and a level filter in the history.
- Console chat window: small blue beetle button opens the history.
- Console chat window: same line format as the history (time, source, level colors, date lines), today's lines replayed on first open, 2000 lines of scrollback.
- Console history: `BugLab:Log(source, text)` API, history kept for 30 days by default (option "History (days)"), formatting helpers.
- Console filter logic (source, text with -exclusion and "phrases", time range presets) in `Core/API/Filter.lua`.
- Window is resizable (grip bottom right), size is saved with the position.
- New white beetle icon `BugLab_Beetle_White_32` for the console source tag.

## 0.1.8-alpha.1
- Window close button back to the standard look (custom tint and cross removed).

## 0.1.7-alpha.1
- Window close button: pure white cross, light blue hover glow.

## 0.1.6-alpha.1
- Ctrl+Shift debug block: gray labels, blue values; new `BugLab:Paint(color, text)` palette helper.
- Window: title moved up; side tab frame and selection glow desaturated (white instead of gold).

## 0.1.5-alpha.1
- Minimap button default position is now 180 (bottom) and snaps at 55, 90 and 180 degrees while dragging.
- Ctrl+Shift over a minimap button adds a {BugLab} debug block (position, button name) to its tooltip.
- Window side tabs now use the Character window look (game atlases), one per module.
- Window: addon name centered in the title bar, description below.
- Renamed `AddonMenu.lua` to `Compartment.lua`.
- Main window: logo 1.5 px further right, one line more space below the description.
- Tooltip info icon is desaturated and tinted in the BugLab blue, like the text.

## 0.1.4-alpha.1
- Minimap button back to the standard LibDBIcon size and border (desaturated), as in 0.1.2.
- Tooltip logo is fully opaque.
- Version display: stage (alpha/beta/latest) in blue, repo counter in gray.
- Options header: own header with logo, name in title size and description; the standard panel title is removed.
- Add Ctrl+Shift+Alt+R hotkey to reload the UI (can be disabled in the options), described in the launcher tooltips with a blue info icon and blue text.

## 0.1.3-alpha.1
- Main window now uses the game's metal frame atlases (clock window style, desaturated) with logo, name and description in the header.
- Minimap button uses LibDBIcon with the clock ring atlas, desaturated; the old own button is gone.
- Show the beetle icon in the settings category list.
- Add a transparent logo next to the launcher tooltips; use the logo in the addon menu entry.

## 0.1.2-alpha.1
- Add detached main window with logo, side tabs (Console, Inspector, Probe) and footer; `/buglab` and `/bl` toggle it, `/buglab help` lists commands.
- Use BugLab_Logo_Outlined_128 as logo in the options header; header with name and description next to the logo; module descriptions inline after the module name.
- Window API in Core/API/Window.lua.
- Add minimap button (desaturated clock border atlas, draggable) with LibDataBroker object, option to hide it, and an entry in the minimap addon menu (Core/Launcher/).

## 0.1.1-alpha.1
- Add logo as addon list icon and in the overview, colored name in the options list.
- Add per-module enable checkboxes with colored module names.
- Restructure addon folder: Lua files in Core/, module folders, Core/API/.

## 0.1.0-alpha.1
- Add addon skeleton: TOC, Libs.xml, Core, Options (Overview, General, Profiles), Commands, deDE/enUS locales.

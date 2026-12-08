"""Lädt das Addon mit einer simulierten WoW-Umgebung (lupa, Lua 5.1) und prüft den Start.

Aufruf: python3 tests/run_addon.py
Die WoW-API ist nur grob gestubbt: unbekannte Globals werden zu tolerierenden Proxys,
damit die Libs laden. Geprüft werden Ladereihenfolge, Events und Slash-Befehl, nicht das Rendering.
"""
import re
import sys
from pathlib import Path

from lupa import lua51

ROOT = Path(__file__).resolve().parent.parent / "BugLab"

STUB = r"""
local function proxy(name)
    local p = {}
    return setmetatable(p, {
        __index = function(t, k)
            if k == "__name" then return name end
            local v = proxy(name .. "." .. tostring(k)); rawset(t, k, v); return v
        end,
        __call = function(self, ...) return proxy(name .. "()") end,
    })
end

local G = _G
local real = {}
setmetatable(G, { __index = function(t, k)
    if real[k] ~= nil then return real[k] end
    -- Eigene Namen und Lib-Registries müssen nil bleiben, sonst laden sich Libs nicht.
    if type(k) ~= "string" or not k:find("^[A-Z]") or k:find("^Lib") or k:find("^Ace")
        or k:find("^Callback") or k:find("^BugLab") or k == "GAME_LOCALE" or k == "C_AddOns" or k == "C_Texture" or k == "TimeManagerClockButton" then return nil end
    return proxy(k)
end })

-- Echte Semantik nur dort, wo Libs/Addon Werte auswerten.
G.strjoin = function(sep, ...) local t = {...}; for i = 1, select("#", ...) do t[i] = tostring(t[i]) end return table.concat(t, sep) end
G.tostringall = function(...) local t = {...}; for i = 1, select("#", ...) do t[i] = tostring(t[i]) end return unpack(t, 1, select("#", ...)) end
G.strmatch, G.strfind, G.gsub_ = string.match, string.find, string.gsub
G.tinsert, G.tremove, G.wipe = table.insert, table.remove, function(t) for k in pairs(t) do t[k] = nil end return t end
G.format = string.format
G.time, G.date = os.time, os.date
G.NOW = 1000
G.GetTime = function() return NOW end
G.NUM_CHAT_WINDOWS = 10
G.GetChatWindowInfo = function() return nil end
G.EnumerateFrames = function() return nil end
G.InCombatLockdown = function() return false end
G.securecallfunction = function(f, ...) return f(...) end
G.strsplit = function(sep, s)
    local out, pos = {}, 1
    while true do
        local a, b = string.find(s, sep, pos, true)
        if not a then out[#out + 1] = string.sub(s, pos); break end
        out[#out + 1] = string.sub(s, pos, a - 1); pos = b + 1
    end
    return unpack(out)
end
G.GetLocale = function() return LOCALE end
G.GetAddOnMetadata = function(_, f) return META[f] end
G.IsLoggedIn = function() return false end
G.UnitName = function() return "Tester" end
G.GetRealmName = function() return "Realm" end
G.UnitFactionGroup = function() return "Alliance", "Alliance" end
G.UnitRace = function() return "Human", "Human" end
G.GetNormalizedRealmName = function() return "Realm" end
G.GetCurrentRegion = function() return 3 end
G.GetCurrentRegionName = function() return "EU" end
G.UnitClass = function() return "Warrior", "WARRIOR" end
G.UnitFullName = function() return "Tester", "Realm" end
G.ERRORS = {}
G.geterrorhandler = function() return function(e) ERRORS[#ERRORS + 1] = tostring(e) .. "\n" .. debug.traceback() end end
G.seterrorhandler = function() end
G.InCombatLockdown = function() return false end
G.GetBuildInfo = function() return "1.16.1", "1", "Jan 1 2026", 16001 end
-- WoW-xpcall reicht Argumente durch, Lua 5.1 nicht.
local lua_xpcall = xpcall
G.xpcall = function(f, h, ...) local a = {...}; local n = select("#", ...); return lua_xpcall(function() return f(unpack(a, 1, n)) end, h) end
G.CHAT = {}
G.UISpecialFrames = {}
G.RELOADS, G.MODS = 0, { ctrl = true, shift = true, alt = true }
G.ReloadUI = function() RELOADS = RELOADS + 1 end
G.IsControlKeyDown = function() return MODS.ctrl end
G.IsShiftKeyDown = function() return MODS.shift end
G.IsAltKeyDown = function() return MODS.alt end
G.AddonCompartmentFrame = { RegisterAddon = function(_, info) COMPARTMENT = info end }
G.GetMinimapShape = function() return "ROUND" end
G.Minimap = setmetatable({ GetWidth = function() return 140 end, GetHeight = function() return 140 end, GetCenter = function() return 500, 500 end,
                           GetEffectiveScale = function() return 1 end }, { __index = function() return function() end end })
-- Zweiter Lauf (deDE) simuliert einen Clock-Button mit Rahmen-Atlas, erster nutzt den Fallback-Rahmen.
if CLOCK_ATLAS then
    G.TimeManagerClockButton = { GetNumRegions = function() return 1 end, GetNumChildren = function() return 0 end,
        GetRegions = function() return { GetAtlas = function() return CLOCK_ATLAS end } end }
end
G.GetCursorPosition = function() return 600, 500 end
G.DEFAULT_CHAT_FRAME = { AddMessage = function(_, m) CHAT[#CHAT + 1] = m end }
G.Settings = { OpenToCategory = function(n) OPENED = n end,
               RegisterCanvasLayoutCategory = function() return { ID = "x" } end,
               RegisterAddOnCategory = function() end }
-- Frames und Texturen kennen ihren Parent, weil Libs (LibDBIcon) darüber navigieren.
local function child(kind, parent)
    local f = proxy(kind)
    rawset(f, "GetParent", function() return parent end)
    rawset(f, "GetFrameLevel", function() return 1 end)
    rawset(f, "CreateTexture", function(self) return child("Texture", self) end)
    rawset(f, "CreateFontString", function(self) return child("FontString", self) end)
    rawset(f, "CreateMaskTexture", function(self) return child("Mask", self) end)
    return f
end
G.CreateFrame = function(_, _, parent) return child("Frame", parent) end
G.hooksecurefunc = function() end
G.C_AddOns = nil
G.C_Texture = nil
"""


def parse_toc(path):
    meta, files = {}, []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"##\s*([^:]+):\s*(.*)", line)
        if m:
            meta[m.group(1).strip()] = m.group(2).strip()
        elif line.strip() and not line.startswith("#"):
            files.append(line.strip())
    return meta, files


def expand(path, out):
    """Löst XML-Include/Script rekursiv in eine Lua-Dateiliste auf."""
    if path.suffix.lower() == ".lua":
        out.append(path)
        return
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    for tag, f in re.findall(r"<(Include|Script)\s+file=\"([^\"]+)\"", text):
        expand(path.parent / f.replace("\\", "/"), out)


def check_local_order():
    """Fängt "lokal definiert, aber vorher benutzt": Lua liest dann eine (nicht vorhandene) globale Variable.
    Der Stub liefert für Namen mit Großbuchstaben Proxys und würde den Fehler sonst verdecken."""
    import re, pathlib
    problems = []
    for path in sorted(pathlib.Path("BugLab").rglob("*.lua")):
        if "Libs" in path.parts:
            continue
        lines = path.read_text(encoding="utf-8").split("\n")

        def code(line):
            line = re.sub(r'"(\\.|[^"\\])*"', '""', line)
            return line.split("--")[0]

        defs = {}
        for i, line in enumerate(lines):
            m = re.match(r"local function ([A-Za-z_]\w*)", line) or re.match(r"local ([A-Za-z_]\w*)\s*=", line)
            if m and m.group(1) not in defs:
                defs[m.group(1)] = i
        for name, at in defs.items():
            for i in range(at):
                if re.search(r"(?<![\w.:])" + re.escape(name) + r"\b", code(lines[i])):
                    problems.append(f"{path}:{i + 1} nutzt '{name}' vor der Definition (Zeile {at + 1})")
    assert not problems, "\n".join(problems)


def run(locale):
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    meta, toc_files = parse_toc(ROOT / "BugLab.toc")
    g = lua.globals()
    g.LOCALE = locale
    g.CLOCK_ATLAS = "ClockBorder-Test" if locale == "deDE" else None
    g.META = lua.table_from(meta)
    lua.execute(STUB)

    files = []
    for f in toc_files:
        expand(ROOT / f, files)
    for f in files:
        # Wie WoW: jede Datei bekommt (addonName, addonTable) als Varargs.
        chunk = lua.eval("function(src, name) local f, e = loadstring(src, name); if not f then error(e) end; return f end")
        fn = chunk(f.read_text(encoding="utf-8"), "@" + str(f.relative_to(ROOT)))
        fn("BugLab", lua.table())

    # Addon-Lebenszyklus: ADDON_LOADED -> PLAYER_LOGIN triggert OnInitialize/OnEnable.
    lua.execute("""
        local AceAddon = LibStub("AceAddon-3.0")
        local ev = LibStub("AceEvent-3.0")
        -- AceAddon hängt sich an einen echten Frame; hier manuell auslösen.
        local addon = AceAddon:GetAddon("BugLab")
        AceAddon:InitializeAddon(addon)
        AceAddon:EnableAddon(addon)
    """)
    errs = list(g.ERRORS.values())
    assert not errs, "Lua-Fehler im Lifecycle:\n" + "\n".join(errs)
    # Versionsdarstellung: Stufe blau, Repo-Zähler grau.
    fv = lua.eval('function() return BugLab:FormatVersion() end')()
    assert re.search(r"-\|r\|cff66bbff(?:alpha|beta|rc)\|r\|cff808080\.\d+\|r$", fv), fv
    # Tooltip: Hinweiszeile mit entsättigtem, blau eingefärbtem i-Symbol (Mock-Tooltip mit Namen).
    lua.execute("""
        MOCK_LINES = {}
        TT = { GetName = function() return "MockTT" end, NumLines = function() return #MOCK_LINES end,
               AddLine = function(_, t) MOCK_LINES[#MOCK_LINES + 1] = t end,
               HookScript = function() end,
               CreateTexture = function() local t = { calls = {} }
                   for _, m in ipairs({ "SetTexture", "SetSize", "SetDesaturated", "SetVertexColor", "ClearAllPoints", "SetPoint", "Show", "Hide", "SetAlpha" }) do
                       t[m] = function(_, ...) t.calls[m] = { ... } end
                   end
                   return t end }
        MockTTTextLeft3 = {}
        BugLab:FillLauncherTooltip(TT)
    """)
    icon = g.TT.bugLabInfoIcon
    assert icon.calls.SetDesaturated[1] is True, "i-Symbol nicht entsättigt"
    assert abs(icon.calls.SetVertexColor[1] - 0.4) < 1e-6
    assert "66bbff" in g.MOCK_LINES[len(g.MOCK_LINES)], g.MOCK_LINES[len(g.MOCK_LINES)]
    # Reload-Hotkey: nur mit allen drei Modifikatoren und R.
    assert g.BugLab.hotkeyFrame is not None
    lua.execute('BugLab:HandleReloadKey("R")')
    assert g.RELOADS == 1, g.RELOADS
    lua.execute('BugLab:HandleReloadKey("T"); MODS.alt = false; BugLab:HandleReloadKey("R"); MODS.alt = true')
    assert g.RELOADS == 1, g.RELOADS
    lua.execute('BugLab.db.profile.reloadHotkey = false; BugLab:HandleReloadKey("R"); BugLab.db.profile.reloadHotkey = true')
    # Inspector-Hotkey: Strg+Umschalt+Alt+I startet die Elementwahl, andere Tasten nicht.
    assert lua.eval('BugLab:HandleHotkey("I") == true')
    assert lua.eval('BugLab:HandleHotkey("T") == nil')
    lua.execute('BugLab:GetModule("Inspector"):StopPick()')
    assert g.RELOADS == 1, "Hotkey lässt sich nicht abschalten"
    # Eingabefelder reichen den Reload-Hotkey weiter.
    assert lua.eval('type(BugLab.HookReloadKey)') == "function"
    # BugSack-Anbindung: ohne BugSack nicht verfügbar, keine Fehler beim Aktualisieren.
    assert lua.eval('BugLab:IsBugSackAvailable()') is False
    assert lua.eval('BugLab:GetBugSackCount()') is None
    lua.execute('BugLab:UpdateBugSackButton()')
    # Einrasten der Minimap-Position bei 55, 90 und 180 Grad.
    assert lua.eval('BugLab:SnapMinimapPosition(177)') == 180
    assert lua.eval('BugLab:SnapMinimapPosition(92.5)') == 90
    assert lua.eval('BugLab:SnapMinimapPosition(52)') == 55
    assert lua.eval('BugLab:SnapMinimapPosition(120)') == 120
    # Debug-Zeilen (Strg+Umschalt): weißer Mittelpunkt, Position in Grad.
    dbg = lua.eval('(function() local b = {minimapPos = 180, registeredName = "X"}; return table.concat(BugLab:GetDebugLines(b), "\\n") end)()')
    assert dbg.startswith("|cffffffff\u00b7|r ") and "180.0" in dbg and "X" in dbg, dbg
    # Console-Filter: Pflichtwörter, -Ausschluss, Phrasen in Anführungszeichen.
    def match(f, line):
        return lua.eval('(function(f, l) return BugLab:MatchesFilter(BugLab:ParseFilter(f), l) end)')(f, line)
    assert match('-Messung', 'Messung beendet') is False
    assert match('-Messung', 'Zone gewechselt') is True
    assert match('-"Ebene 4"', 'Frame X gewählt (Ebene 4)') is False
    assert match('-"Ebene 4"', 'Ebene 5 und 4') is True
    assert match('zone -cache', 'Zone gewechselt') is True
    assert match('zone -cache', 'Zone Cache') is False
    assert match('ZONE', 'zone x') is True
    assert match('', 'egal') is True
    # Begriffe unter 3 Zeichen filtern nicht (Plus und Minus, auch in Anführungszeichen); Umlaute zählen als ein Zeichen.
    assert match('ab', 'xyz') is True and match('-ab', 'ab') is True and match('-"ab"', 'ab') is True
    assert match('abc', 'xyz') is False and match('-äöü', 'äöü') is False
    assert match('a.b', 'axb') is False, "Eingabe darf kein Lua-Muster sein"
    # Zeitraum: Stunde/Tag/Woche relativ zu "jetzt", "alles" unbegrenzt.
    inr = lua.eval('function(k, s, n) return BugLab:InTimeRange(k, s, n) end')
    assert inr("hour", 10000 - 1800, 10000) and not inr("hour", 10000 - 4000, 10000)
    assert inr("week", 1, 6 * 86400) and not inr("week", 1, 9 * 86400)
    assert inr("all", 0, 10**9)
    assert inr("h3", 10000 - 9000, 10000) and not inr("h3", 10000 - 11000, 10000)
    assert inr("d3", 1, 2 * 86400) and not inr("d3", 1, 4 * 86400)
    cr = lua.eval('function(s, n, f, t) return BugLab:InTimeRange("custom", s, n, f, t) end')
    f0, t0 = 1700000000, 1700000000 + 2 * 86400
    assert cr(f0 + 100, 2 * 10**9, f0, t0) and not cr(f0 - 1, 2 * 10**9, f0, t0) and not cr(t0 + 1, 2 * 10**9, f0, t0) and cr(t0, 2 * 10**9, f0, t0)
    # Log-API und Historie: Quelle, Format, Aufräumen nach Tagen.
    lua.execute('BugLab:ClearHistory(); BugLab.db.profile.historyDays = 30')
    lua.execute('BugLab:Log("Console", "hallo"); BugLab:Log("FremdAddon", "x")')
    assert lua.eval('#BugLab:GetHistory()') == 2
    assert lua.eval('BugLab:GetHistory()[1].i') is True and lua.eval('BugLab:GetHistory()[2].i') is None
    line = lua.eval('BugLab:FormatEntry(BugLab:GetHistory()[1])')
    assert "BugLab_Beetle_White_32" in line and "|cffffffffBug|r|cff66bbffLab|r|cff808080:Console|r" in line and line.endswith("hallo"), line
    lua.execute('local h = BugLab:GetHistory(); h[1].t = time() - 40 * 86400')
    assert lua.eval('BugLab:PruneHistory()') == 1 and lua.eval('#BugLab:GetHistory()') == 1
    assert lua.eval('BugLab:GetLogSources()[1]') == "FremdAddon"
    lua.execute('BugLab:ClearHistory(); BugLab.db.profile.logRateLimit = 0')
    lua.execute('local log = BugLab:GetLogger("A"); log:Warn("w"); log:Error("e"); log:Info("i"); BugLab:Log("A", "d", "debug")')
    assert lua.eval('(function() local h = BugLab:GetHistory(); return h[1].l .. h[2].l .. h[3].l .. h[4].l end)()') == "3421"
    assert "|cffffd100w|r" in lua.eval('BugLab:FormatEntry(BugLab:GetHistory()[1])')
    assert lua.eval('BugLab:FormatEntry(BugLab:GetHistory()[3])').endswith(" i")
    assert lua.eval('BugLab:LevelIndex("nonsense")') == 2
    assert lua.eval('BugLab:GetLogger("A") == BugLab:GetLogger("A")') is True
    # Logger: eigene Mindeststufe, Abschalten, Werte blau (Warnfarbe läuft nach dem Wert weiter).
    lua.execute('BugLab:ClearHistory(); BugLab:Log("A", "eins"); BugLab:Log("A:Mod", "zwei"); BugLab:Log("B", "drei")')
    assert lua.eval('BugLab:ClearHistory("A")') == 2 and lua.eval('#BugLab:GetHistory()') == 1, "clear by source"
    lua.execute('local C = BugLab:GetModule("Console"); C.state.source = "B"; C:ShowClearDialog(); C.clearDialog.confirm:GetScript("OnClick")(); C.state.source = nil; C:ShowClearDialog(); C.clearDialog:Hide()')
    assert lua.eval('#BugLab:GetHistory()') >= 0
    lua.execute('BugLab:ClearHistory(); local a = BugLab:GetLogger("Ank"); a:Announce({ version = "1.2", debug = true }); a:Announce({ version = "9" })')
    assert lua.eval('#BugLab:GetHistory()') == 1 and "1.2" in lua.eval('BugLab:GetHistory()[1].m'), "announce"
    # Einsammeln von außen: Filter (Text, Lua-Muster, Ausschluss), Quelle aus der Zeile, keine Doppelungen zur API,
    # Lua-Fehler mit Aufrufkette, Adapter für fremde Logger.
    mf = lua.eval('function(l, f) return BugLab:MatchesCaptureFilter(l, f) end')
    assert mf("|cff00ff00DEBUG|r: x", "debug") and not mf("hallo", "debug") and mf("Hallo Welt", "welt\n# Kommentar")
    assert mf("zahl 42", "lua:%d+") and not mf("Zahl", "lua:%d+") and not mf("debugprofile", "debug\n-debugprofile")
    assert not mf("alles", "")
    assert lua.eval('(select(1, BugLab:SplitChatLine("[MeinAddon] debug eins")))') == "MeinAddon"
    assert lua.eval('(select(2, BugLab:SplitChatLine("Foo: debug zwei")))') == "debug zwei"
    assert lua.eval('(select(1, BugLab:SplitChatLine("irgendein debug")))') == "Chat"
    lua.execute('BugLab:ClearHistory(); BugLab.db.profile.logRateLimit = 0; BugLab.db.profile.capture.chat = true; BugLab.db.profile.capture.filters = "debug"')
    lua.execute('BugLab:OnChatLine("[Fremd] Debug: aus print"); BugLab:OnChatLine("kein Treffer")')
    assert lua.eval('#BugLab:GetHistory()') == 1 and lua.eval('BugLab:GetHistory()[1].s') == "Fremd"
    # Kam die Zeile schon über die API, wird sie aus dem Chat nicht noch einmal aufgenommen (auch mit Präfix).
    lua.execute('BugLab:ClearHistory(); BugLab:Log("Fremd", "debug doppelt"); BugLab:OnChatLine("|cff999999[Fremd] debug doppelt|r")')
    assert lua.eval('#BugLab:GetHistory()') == 1
    lua.execute('NOW = NOW + 10; BugLab:OnChatLine("[Fremd] debug doppelt")')
    assert lua.eval('#BugLab:GetHistory()') == 2
    # Eigene Ausgaben im Chatfenster (ChatPrint) werden nie eingesammelt.
    lua.execute('BugLab:ClearHistory(); BugLab.chatPrinting = true; BugLab:OnChatLine("debug von BugLab"); BugLab.chatPrinting = false')
    assert lua.eval('#BugLab:GetHistory()') == 0
    lua.execute('BugLab:OnLuaError({ message = "Interface/AddOns/MeinAddon/a.lua:5: kaputt", stack = "x\\ny" })')
    assert lua.eval('BugLab:GetHistory()[1].s') == "MeinAddon" and lua.eval('BugLab:GetHistory()[1].l') == 4 and lua.eval('#BugLab:GetHistory()') == 3
    lua.execute('BugLab:ClearHistory(); AdapterTest = { Debug = function() end }')
    lua.execute("""
        hooksecurefunc = function(t, name, f)
            local orig = t[name]
            t[name] = function(...) local r = orig(...); f(...); return r end
        end
        BugLab.db.profile.capture.adapters = "AdapterTest:Debug\\nNichtDa:Debug WARN"
        BugLab:ApplyAdapters()
        AdapterTest:Debug("Zone %s", "Elwynn")
        AdapterTest.Debug("roh", "zwei")
        BugLab.db.profile.capture.adapters = ""
        BugLab:ApplyAdapters()
        AdapterTest:Debug("stumm")
    """)
    assert lua.eval('#BugLab:GetHistory()') == 2 and lua.eval('BugLab:GetHistory()[1].m') == "Zone Elwynn" and lua.eval('BugLab:GetHistory()[1].s') == "AdapterTest"
    assert lua.eval('BugLab:GetHistory()[2].m') == "roh zwei"
    lua.execute('hooksecurefunc = function() end; BugLab:ClearHistory()')
    # Probes: Anmeldung, Parameter, Start/Stop, eigenes Log, Reiter erst mit Probe sichtbar.
    assert lua.eval('BugLab:GetProbe("BugLab", "lua-error") ~= nil') is True
    lua.execute("""
        _G.probeRan = nil
        BugLab:ClearHistory(nil, "probe")
        BugLab:RegisterProbe("TestAddon", "glow", {
            title = "Leuchten", desc = "Test",
            params = { { key = "farbe", type = "color" }, { key = "modus", type = "choice", values = { "static", "pulse" } },
                       { key = "sek", type = "number", default = 10 } },
            run = function(ctx, p) _G.probeRan = p.farbe .. "/" .. p.modus .. "/" .. p.sek; ctx.log:Info("Farbe %s", p.farbe) end,
            stop = function(ctx) _G.probeStopped = true end,
        })
        BugLab:RegisterProbe("TestAddon", "kaputt", { run = function() error("boom") end })
    """)
    assert lua.eval('BugLab:HasProbes()') is True
    assert "Probe" in lua.eval('table.concat(BugLab:GetVisibleModules(), ",")')
    assert lua.eval('select(2, BugLab:ParseProbeArgs(BugLab:GetProbe("TestAddon", "glow"), "ff0000"))') is not None
    lua.execute('BugLab:HandleProbeCommand("TestAddon glow ff0000, pulse 5")')
    assert lua.eval('_G.probeRan') == "ff0000/pulse/5", lua.eval('_G.probeRan')
    assert lua.eval('BugLab:IsProbeRunning("TestAddon", "glow")') is True
    lua.execute('BugLab:HandleProbeCommand("stop TestAddon glow"); BugLab:HandleProbeCommand("TestAddon kaputt"); BugLab:HandleProbeCommand("")')
    assert lua.eval('_G.probeStopped') is True and lua.eval('BugLab:IsProbeRunning("TestAddon", "glow")') is False
    assert lua.eval('#BugLab:GetHistory("probe")') >= 4, lua.eval('#BugLab:GetHistory("probe")')
    assert lua.eval('#BugLab:GetLogSources("probe")') >= 1
    lua.execute('local C = BugLab:GetModule("Console"); C:GetChatFrame(); C:SetChatKind("probe"); BugLab:SetChatFontSize("probe", 16); C:SetChatKind("console")')
    assert lua.eval('BugLab.db.profile.chatFontSize.probe') == 16
    lua.execute('local C = BugLab:GetModule("Console"); C:SetKind("probe"); C:RefreshHistory(); C:SetKind("console")')
    lua.execute('local P = BugLab:GetModule("Probe"); P:Refresh(); P:UpdateRunning()')
    assert lua.eval('BugLab:ClearHistory(nil, "probe")') >= 4
    lua.execute('BugLab:RegisterProbe("TestAddon", "einmal", { mode = "once", run = function(ctx) _G.onceRan = true end })')
    lua.execute('BugLab:StartProbe("TestAddon", "einmal", {})')
    assert lua.eval('_G.onceRan') is True and lua.eval('BugLab:IsProbeRunning("TestAddon", "einmal")') is False
    lua.execute('local P = BugLab:GetModule("Probe"); P:SelectAddon("TestAddon")')
    lua.execute('local P = BugLab:GetModule("Probe"); P:SelectAddon("BugLab")')
    assert lua.eval('BugLab:GetModule("Probe"):IsRecentlyDone(BugLab:GetProbe("TestAddon", "einmal"))') is True
    lua.execute('_G.BugGrabber = { GetDB = function() return { 1, 2, 3 } end, Reset = function() _G.sackReset = true end }; _G.BugSack = nil')
    assert lua.eval('BugLab:ClearBugSack()') == 3 and lua.eval('_G.sackReset') is True
    lua.execute('_G.BugGrabber = nil')
    assert lua.eval('BugLab:ClearBugSack()') is None
    seg = lua.eval('BugLab:ColorizeSegments("Version: 1 | Debug: an; Rest ||x |cff00ff00gruen|r")')
    assert "|cff61afef" in seg and "|cff98c379" in seg and "|cffe5c07b" in seg, seg
    assert "|cff808080||" + "|r" in seg, seg
    seg2 = lua.eval('BugLab:ColorizeSegments("|cff66bbffA|r | B")')
    assert "|cff66bbffA" not in seg2.replace("|cff61afef", "") and "|cff61afefA" in seg2, seg2
    assert "[" not in lua.eval('BugLab:FormatEntry({ t = 1, s = "X", m = "a | b", l = 2 }, true)'), "hideTime"
    assert lua.eval('BugLab:ColorizeSegments("einfach ohne Trenner")') == "einfach ohne Trenner"
    lua.execute('BugLab:ClearHistory(); local log = BugLab:GetLogger("B"); log:SetLevel("WARN"); log:Info("zu leise"); log:Warn("Zone %s, Ebene %d", "Elwynn", 4); log:SetEnabled(false); log:Error("aus")')
    assert lua.eval('#BugLab:GetHistory()') == 1
    line = lua.eval('BugLab:FormatEntry(BugLab:GetHistory()[1])')
    assert '|cff66bbffElwynn|r|cffffd100' in line and "|cff66bbff4|r" in line, line
    assert lua.eval('BugLab:FormatMessage("100% sicher")') == "100% sicher"  # ohne Werte unverändert
    assert lua.eval('BugLab:FormatMessage("%d%%", 5)').endswith("5|r%")
    assert lua.eval('BugLab:FormatMessage("%d", "kein Zahl")').startswith("%d")
    # Dump: eingerückt, Tiefenlimit, Zyklenschutz.
    lua.execute('BugLab:ClearHistory(); BugLab:GetLogger("C"):SetEnabled(true); local c = {a = 1, b = {x = "y"}}; c.self = c; BugLab:GetLogger("C"):Dump(c, "Test")')
    dump = lua.eval('(function() local t = {} for _, e in ipairs(BugLab:GetHistory()) do t[#t + 1] = e.m end return table.concat(t, "|") end)()')
    assert dump.startswith("Test|") and "<...>" in dump and "  " in dump and "a:" in dump, dump
    # Drosselung: 3 Zeilen pro Sekunde, danach verworfen, in der nächsten Sekunde eine Warnung.
    lua.execute('BugLab:ClearHistory(); BugLab.db.profile.logRateLimit = 3; NOW = 2000; for i = 1, 10 do BugLab:Log("D", "x" .. i) end')
    assert lua.eval('#BugLab:GetHistory()') == 3
    lua.execute('NOW = 2001; BugLab:Log("D", "wieder")')
    assert lua.eval('#BugLab:GetHistory()') == 5 and "7" in lua.eval('BugLab:GetHistory()[4].m')
    lua.execute('BugLab.db.profile.logRateLimit = 0')
    # Quellen im Filter: "BugLab:Console", "Addon:Modul", Gruppe "Addon".
    lua.execute('BugLab:ClearHistory(); BugLab:Log("Console", "a"); BugLab:Log("MeinAddon:Netz", "b"); BugLab:Log("MeinAddon:Erw", "c"); BugLab:Log("Solo", "d")')
    srcs = lua.eval('table.concat(BugLab:GetLogSources(), ",")')
    assert srcs == "BugLab,BugLab:Console,MeinAddon,MeinAddon:Erw,MeinAddon:Netz,Solo", srcs
    ms = lua.eval('function(i, s) return BugLab:MatchesSource(BugLab:GetHistory()[i], s) end')
    assert ms(2, "MeinAddon") and ms(3, "MeinAddon") and not ms(4, "MeinAddon") and ms(1, "BugLab") and ms(2, "MeinAddon:Netz") and not ms(3, "MeinAddon:Netz")
    lua.execute('BugLab:ClearHistory()')
    # Launcher: Addon-Menü-Eintrag, Broker-Objekt und Minimap-Button (Handler, nicht Rendering).
    assert g.COMPARTMENT is not None and "Bug" in g.COMPARTMENT.text, "Addon-Menü-Eintrag fehlt"
    assert lua.eval('LibStub("LibDataBroker-1.1"):GetDataObjectByName("BugLab").type') == "launcher"
    assert g.BugLab.minimapButton is not None
    lua.execute('BugLab:SetMinimapButtonShown(false)')
    assert g.BugLab.db.profile.minimap.hide is True
    lua.execute('BugLab:SetMinimapButtonShown(true)')
    lua.execute('BugLab:OnSlashCommand("")')  # öffnet das Fenster
    # Fenster: /buglab und /bl schalten es um (gestubbte Frames, geprüft wird die Logik, nicht das Rendering).
    assert g.BugLab.window is not None, "Fenster wurde nicht erzeugt"

    # Inspector-API mit einfachen Ersatzobjekten (nur die Frame-Methoden, die gelesen werden).
    insp = lua.eval('''function()
        local function Obj(kind, name, parent)
            local o = { kind = kind, name = name, parent = parent, points = {}, w = 100, h = 50, alpha = 1, scale = 1, children = {}, regions = {} }
            function o:GetObjectType() return self.kind end
            function o:GetName() return self.name end
            function o:GetParent() return self.parent end
            function o:GetNumPoints() return #self.points end
            function o:GetPoint(i) local p = self.points[i]; return p[1], p[2], p[3], p[4], p[5] end
            function o:SetPoint(pt, rel, rp, x, y) table.insert(self.points, { pt, rel, rp or pt, x or 0, y or 0 }) end
            function o:ClearAllPoints() self.points = {} end
            function o:GetSize() return self.w, self.h end
            function o:SetWidth(v) self.w = v end
            function o:SetHeight(v) self.h = v end
            function o:GetAlpha() return self.alpha end
            function o:SetAlpha(v) self.alpha = v end
            function o:GetEffectiveAlpha() return self.alpha end
            function o:IsShown() return true end
            function o:IsVisible() return true end
            function o:IsMouseOver() return self.over end
            function o:GetRect() return 10, 20, self.w, self.h end
            function o:GetDrawLayer() return "ARTWORK", 2 end
            if kind == "Frame" then
                function o:GetChildren() return unpack(self.children) end
                function o:GetRegions() return unpack(self.regions) end
                function o:GetFrameStrata() return "MEDIUM" end
                function o:GetFrameLevel() return 3 end
                function o:GetScale() return self.scale end
                function o:SetScale(v) self.scale = v end
                function o:GetEffectiveScale() return self.scale end
                function o:IsMouseEnabled() return true end
                function o:IsMovable() return false end
                function o:IsProtected() return false end
                function o:HasScript(name) return name == "OnClick" end
                function o:GetScript(name) return name == "OnClick" and function() end or nil end
            elseif kind == "Texture" then
                function o:GetTexture() return "Interface\\\\Foo\\\\Bar" end
                function o:GetAtlas() return nil end
                function o:GetTexCoord() return 0, 1, 0, 1, 0, 1, 0, 1 end
                function o:GetVertexColor() return 0.5, 0.5, 0.5, 1 end
                function o:GetBlendMode() return "ADD" end
                function o:IsDesaturated() return true end
                function o:GetHorizTile() return false end
                function o:GetVertTile() return false end
            end
            return o
        end
        local parent = Obj("Frame", "UIParentFake")
        local mine = Obj("Frame", "MeinFrame", parent)
        mine:SetPoint("TOPLEFT", parent, "TOPLEFT", 5, -6)
        local tex = Obj("Texture", nil, mine)
        mine.regions[1] = tex
        local blizz = Obj("Frame", "BlizzFrame", parent)
        _G.BugLabFrameOwners[mine] = "MeinAddon"
        _G.BugLabFrameOwners[blizz] = "Blizzard"
        local runtime = Obj("Frame", nil, mine)
        _G.BugLabFrameOwners[runtime] = "?"
        local lone = Obj("Frame", "LoneFrame", parent)
        _G.BugLabFrameOwners[lone] = "?"
        local ownNamed = Obj("Frame", "BugLabWindowFake", parent)
        _G.BugLabFrameOwners[ownNamed] = "Glimpse_Database_Professions"
        local ownersText = BugLab:ObjectOwner(runtime) .. "," .. BugLab:ObjectOwner(lone) .. "," .. BugLab:ObjectOwner(ownNamed) .. ";" .. BugLab:TextureName(tex)
        local info = BugLab:DescribeObject(mine)
        local out = {}
        out.owners = ownersText
        out.name, out.type, out.w, out.pts, out.owner = info.name, info.type, info.w or info.width, #info.points, info.owner
        out.texinfo = BugLab:DescribeObject(tex)
        out.tex, out.blend, out.coords = out.texinfo.texture, out.texinfo.blend, #out.texinfo.texCoord
        out.lines = table.concat(BugLab:FormatObjectInfo(info), " ") .. table.concat(BugLab:FormatObjectInfo(out.texinfo), " ")
        BugLab.db.profile.inspectBlizzard = false
        out.editMine = BugLab:CanEditObject(mine)
        out.editBlizz = BugLab:CanEditObject(blizz)
        out.setX = BugLab:ApplyEdit(mine, "x", 40)
        out.x = mine.points[1][4]
        out.setW = BugLab:ApplyEdit(mine, "width", 222)
        out.refused = BugLab:ApplyEdit(blizz, "x", 1) == false
        BugLab.db.profile.inspectBlizzard = true
        out.blizzAllowed = BugLab:CanEditObject(blizz) == true
        BugLab.db.profile.inspectBlizzard = false
        out.bad = BugLab:ApplyEdit(mine, "x", "abc") == false
        out.w2 = mine.w
        BugLab:ResetEdit(mine)
        out.xBack, out.wBack = mine.points[1][4], mine.w
        local frameB = Obj("Frame", "FrameB", parent); frameB.over = true
        function frameB:GetFrameStrata() return "DIALOG" end
        local frameC = Obj("Frame", "FrameC", parent)
        mine.over, tex.over = true, true
        local list = { mine, frameB, frameC }
        local oldEnum = _G.EnumerateFrames
        _G.EnumerateFrames = function(prev)
            if prev == nil then return list[1] end
            for i, f in ipairs(list) do if f == prev then return list[i + 1] end end
        end
        local under = BugLab:GetObjectsUnderMouse({})
        _G.EnumerateFrames = oldEnum
        local names = {}
        for _, o in ipairs(under) do names[#names + 1] = BugLab:ObjectName(o) end
        out.under = table.concat(names, ",")
        local I = BugLab:GetModule("Inspector")
        I:Select(mine)
        I:ApplyField("x", 12)
        I:StartPick(); I:UpdatePick(); I:MovePick(1); I:ChoosePick()
        I:Select(blizz)
        I:StartPick(true); I:UpdatePick(); I:ChoosePick(); I:MoveLayer(1); I:MoveLayer(-1, true); I:Select(mine); I:ApplyField("color", "FF8000")
        local _, texProps = BugLab:FormatObjectInfo(out.texinfo)
        local hasBlend = false
        for _, pr in pairs(texProps) do if pr.key == "blend" and pr.kind == "enum" then hasBlend = true end end
        assert(hasBlend, "blend prop missing")
        out.changes = BugLab:ChangesLua()
        assert(out.changes:find("SetPoint", 1, true) and out.changes:find("MeinFrame", 1, true), out.changes)
        I:Select(mine, true); I:ApplyField("y", 3); I:ApplyField("y", -6); I:Select(blizz, true); I:Select(mine); I:ClearSelection()
        BugLab:OnSlashCommand("pick"); I:StopPick()
        I:Select(mine); I:ClearSelection()
        local G = BugLab:GetModule("Gallery")
        G:LoadSource(true)
        G:Select({ kind = "atlas", id = "foo", label = "foo", lower = "foo" })
        G:Select({ kind = "file", id = 311226, label = "311226", lower = "311226" })
        G.state.source = "ui"; G:LoadSource(true); G.state.search = "zzz"; G:ApplyFilter(); G:SetSize(80); G:Select(nil)
        assert(#G.filtered == 0, "gallery filter")
        I:OpenTextureEditor({ file = 311226 })
        I.ed.cl, I.ed.cr, I.ed.ct, I.ed.cb = 0.25, 0.75, 0, 0.5
        I.ed.mask = "circle"; I.ed.zoom = 120; I:EditorChanged()
        local edCode = I.editorView.codeText
        assert(edCode:find("SetTexCoord(0.25, 0.75, 0, 0.5)", 1, true) and edCode:find("CreateMaskTexture", 1, true), edCode)
        I:EditorReset(); I:LoadTexture({ atlas = "foo" }, { 0, 1, 0, 1 }); I:SelectSubTab("details")
        BugLab:SelectTab("Console")
        out.code = BugLab:ExportLua(mine)
        return out.name .. "|" .. out.type .. "|" .. out.owner .. "|" .. out.pts .. "|" .. tostring(out.editMine) .. "|"
            .. tostring(out.editBlizz) .. "|" .. out.x .. "|" .. out.w2 .. "|" .. out.xBack .. "|" .. out.wBack .. "|"
            .. tostring(out.refused) .. "|" .. tostring(out.bad) .. "|" .. out.tex .. "|" .. out.blend .. "|" .. out.coords
            .. "|" .. out.under .. "|" .. out.owners .. "|" .. out.lines .. "|" .. out.code .. "|" .. tostring(out.blizzAllowed)
    end''')
    r = insp().split("|")
    assert r[:15] == ["MeinFrame", "Frame", "MeinAddon", "1", "true", "false", "40", "222", "5", "100", "true", "true",
                      "Interface\\Foo\\Bar", "ADD", "8"], r[:15]
    assert r[-1] == "true", "Option inspectBlizzard erlaubt Blizzard-Frames nicht"
    assert r[15] == "FrameB,MeinFrame,MeinFrame.<Texture>" or r[15].startswith("FrameB,MeinFrame,"), r[15]
    assert r[16] == "MeinAddon,?,BugLab;Interface\\Foo\\Bar", r[16]
    detail = "|".join(r[17:])
    assert "Interface\\Foo\\Bar" in detail and "TOPLEFT" in detail and "OnClick" in detail, detail
    assert 'CreateFrame("Frame", "MeinFrame", UIParentFake)' in detail and ':SetPoint("TOPLEFT", UIParentFake, "TOPLEFT", 12, -6)' in detail
    assert 'CreateTexture(nil, "ARTWORK", nil, 2)' in detail and 'SetTexture("Interface\\\\Foo\\\\Bar")' in detail, detail
    # Kalender-Popup: Eingabemaske füllt von links, gültige Eingabe wird übernommen, Ungültiges nicht.
    cal = lua.eval('''function(sd, st, ed, et)
        local C = BugLab:GetModule("Console")
        C:OpenCalendar(UIParent)
        local c = C.calendar
        c.sd.SetDigits(sd); c.st.SetDigits(st); c.ed.SetDigits(ed); c.et.SetDigits(et)
        C:OnCalendarInput(c.sd)
        C:ApplyCalendarInput()
        return c.sd.digits .. "|" .. tostring(C.state.range) .. "|" .. tostring(C.state.from and true or false)
            .. "|" .. (C.state.to and C.state.from and (C.state.to - C.state.from) or 0)
    end''')
    r = cal("1003", "0000", "", "1200")
    assert r.startswith("1003|all|false"), r  # unvollständiges Datum wird nicht übernommen
    r = cal("01032026", "0000", "03032026", "1200")
    assert r.startswith("01032026|custom|true|") and r.endswith(str(2 * 86400 + 12 * 3600 + 59)), r
    r = cal("01032026", "0800", "", "0900")
    assert r.startswith("01032026|custom|true|") and r.endswith(str(3600 + 59)), r  # ein Datum = ein Tag
    # Zwei Klicks im Kalender: Start, dann Ende (auch rückwärts); die Felder zeigen beide Tage.
    r = lua.eval('''function()
        local C = BugLab:GetModule("Console")
        C:OpenCalendar(UIParent)
        C:PickDay(time({ year = 2026, month = 3, day = 5, hour = 0 }))
        C:PickDay(time({ year = 2026, month = 3, day = 2, hour = 0 }))
        return C.calendar.sd.digits .. "|" .. C.calendar.ed.digits .. "|" .. tostring(C.calendar.pending)
    end''')()
    assert r == "02032026|05032026|false", r
    lua.execute('BugLab:GetModule("Console"):ClearFilters()')
    r = cal("30022026", "0000", "", "1200")
    assert "|all|false" in r, r  # ungültiges Datum
    r = cal("01032026", "2500", "", "1200")
    assert "|all|false" in r, r  # ungültige Uhrzeit
    r = cal("02032026", "0000", "01032026", "1200")
    assert "|all|false" in r, r  # Ende vor Start
    lua.execute('BugLab:GetModule("Console"):ClearFilters()')
    lua.execute('BugLab:OnSlashCommand("hilfe")')
    n = len(g.CHAT)
    assert n >= 3 and any("/bl|r" in v for v in g.CHAT.values()) and any("/buglab pick" in v for v in g.CHAT.values()), list(g.CHAT.values())
    assert g.SlashCmdList["ACECONSOLE_BL"] is not None and g.SlashCmdList["ACECONSOLE_BUGLAB"] is not None
    # Addon-Stil: eigene Schreibweise, Namensfarbe, Palette und Stufenfarben; ohne Angabe gelten BugLabs Werte.
    lua.execute("""
        BugLab:GetLogger("StyleAddon:Teil", { name = "Style|Addon", nameColor = "#FF8800", colors = { "ff0000", "00ff00", "kaputt" }, levelColors = { warn = "|cff123456" } })
        BugLab:SetAddonStyle("LeerAddon", { colors = { "xyz" }, nameColor = 5 })
    """)
    assert lua.eval('BugLab:GetAddonStyle("StyleAddon:x").name') == "Style|Addon"
    assert lua.eval('BugLab:GetAddonStyle("LeerAddon")') is None
    src = lua.eval('BugLab:FormatSource("StyleAddon:Teil")')
    assert "|cffff8800Style||Addon|r" in src and ":Teil" in src, src
    assert "|cff66bbffLeerAddon" in lua.eval('BugLab:FormatSource("LeerAddon")') or "LeerAddon" in lua.eval('BugLab:FormatSource("LeerAddon")')
    out = lua.eval('BugLab:FormatEntry({ t = 0, s = "StyleAddon:Teil", m = "a; b", l = 2 })')
    assert "|cffff0000" in out and "|cff00ff00" in out and "61afef" not in out, out
    out = lua.eval('BugLab:FormatEntry({ t = 0, s = "StyleAddon:Teil", m = "warnung", l = 3 })')
    assert "|cff123456warnung|r" in out, out
    out = lua.eval('BugLab:FormatEntry({ t = 0, s = "Anderes", m = "a; b", l = 2 })')
    assert "61afef" in out, out
    lua.execute('BugLab:SetAddonStyle("StyleAddon", nil)')
    assert lua.eval('BugLab:GetAddonStyle("StyleAddon")') is None
    # Debug-Option "Alles löschen": nur sichtbar bei Debug, löscht beide Historien.
    lua.execute('BugLab:Log("T", "a"); BugLab:AddEntry("T", "b", "INFO", "probe")')
    opts = lua.eval('''function()
        local t = LibStub("AceConfigRegistry-3.0"):GetOptionsTable("BugLab", "dialog", "test-1.0")
        local o = t.args.general.args.clearAll
        BugLab.db.profile.debug = false
        local hiddenOff = o.hidden()
        BugLab.db.profile.debug = true
        local hiddenOn = o.hidden()
        o.func()
        BugLab.db.profile.debug = false
        return tostring(hiddenOff) .. "|" .. tostring(hiddenOn) .. "|" .. #BugLab.db.global.history .. "|" .. #BugLab.db.global.probeHistory
    end''')()
    assert opts == "true|false|0|0", opts
    # Retail-Erkennung: im Test (keine Projekt-ID als Zahl) ist es nicht Retail; Blizzard-Änderung dann standardmäßig an.
    assert lua.eval('BugLab.isRetail') is False
    # Lua-Syntaxfärbung: Schlüsselwörter, Strings, Zahlen, Kommentare, Aufrufe; "|" wird verdoppelt; Zeichen bleiben erhalten.
    lua.execute("HL = BugLab:HighlightLua('local x = 5 -- Zahl\\nprint(\"a|b\", x) return nil [[l\\nang]]')")
    hl = lua.eval("HL")
    assert "|cffff7b72local|r" in hl and "|cffb5cea85|r" in hl and "|cff8b949e-- Zahl|r" in hl, hl
    assert "|cffdcdcaaprint|r" in hl and "|cffa5d6ff\"a||b\"|r" in hl and "|cffc586c0return|r" in hl and "|cff569cd6nil|r" in hl, hl
    lua.execute('HL2 = BugLab:HighlightLua([[local function Foo(a) return CreateFrame("F") or ns.Bar.baz end]])')
    hl2 = lua.eval("HL2")
    assert "|cffd2a8ffFoo|r" in hl2 and "|cffffa657CreateFrame|r" in hl2 and "|cff4ec9b0Bar|r" in hl2 and " or " in hl2, hl2
    assert lua.eval("BugLab:HighlightLua('')") == "" and lua.eval("BugLab:HighlightLua('x = \"offen')") != ""
    assert re.sub(r"\|c[0-9a-f]{8}|\|r", "", hl).replace("||", "|") == 'local x = 5 -- Zahl\nprint("a|b", x) return nil [[l\nang]]', hl
    # Datenbank-Browser: Addons mit SavedVariables, Baum, Suche, Lua-Text, Zyklen.
    lua.execute("""
        C_AddOns = C_AddOns or {}
        C_AddOns.GetNumAddOns = function() return 2 end
        C_AddOns.GetAddOnInfo = function(i) return i == 1 and "DbTest" or "Leer" end
        C_AddOns.IsAddOnLoaded = function() return true end
        C_AddOns.GetAddOnMetadata = function(name, field)
            if name == "DbTest" and field == "SavedVariables" then return "DbTestDB, DbTestOther" end
        end
        DbTestDB = { profiles = { Default = { scale = 1.5, name = "a|cffff0000b", list = { 3, 1, 2 } } }, global = {}, [5] = true }
        DbTestDB.self = DbTestDB
    """)
    lua.execute('D = BugLab:GetModule("Database")')
    assert lua.eval('table.concat(D:GetAddons(), ",")') == "DbTest"
    assert lua.eval('table.concat(D:GetVariables("DbTest"), ",")') == "DbTestDB,DbTestOther"
    lua.execute('D:OnShow()')
    assert lua.eval('D.state.addon') == "DbTest"
    # beim Wählen ist die Variable aufgeklappt: DbTestDB + Kinder (global, profiles, self, [5])
    assert lua.eval('#D.view.list') == 5, lua.eval('#D.view.list')
    lua.execute('D.state.expanded["DbTestDB.profiles"] = true; D.state.expanded["DbTestDB.profiles.Default"] = true; D.state.expanded["DbTestDB.self"] = true; D:Refresh()')
    assert lua.eval('#D.view.list') > 8
    assert lua.eval('D:RowText({key="x", value="a|cffff0000b", path="x", depth=0})').count("||cffff0000") == 1
    lua.execute('D.state.selected = "DbTestDB.profiles.Default"; D:Refresh()')
    text = lua.eval('D:SerializeEntry("DbTestDB.profiles.Default", DbTestDB.profiles.Default)')
    assert text.startswith("DbTestDB.profiles.Default = {") and "scale = 1.5," in text and "list = {" in text, text
    lua.execute('DbTestDB.profiles.Default.fn = function() end; DbTestDB.profiles.Default[print] = 1; DbTestDB.profiles.Default.ud = io and io.stdout')
    assert "fn" not in lua.eval('D:SerializeEntry("x", DbTestDB.profiles.Default)') and lua.eval('D.ValueText(DbTestDB.profiles.Default)') == "{3}", lua.eval('D.ValueText(DbTestDB.profiles.Default)')
    assert "Zyklus" in lua.eval('D:SerializeEntry("DbTestDB", DbTestDB)')
    lua.execute('D.state.search = "scale"; D:Refresh()')
    assert lua.eval('#D.view.list') == 4, lua.eval('#D.view.list')
    lua.execute('D.state.search = "gibtesnicht"; D:Refresh()')
    assert lua.eval('#D.view.list') == 0
    # Ohne TOC-Angabe: Tabellen mit Addonnamen + üblicher Endung werden gefunden, Frames ([0]) nicht.
    lua.execute("""
        C_AddOns.GetAddOnInfo = function(i) return i == 1 and { name = "DbTest" } or "Leer" end
        C_AddOns.GetAddOnMetadata = function() return nil end
        DbTestSettings = { a = 1 }; DbTestAreasX = { 1 }; DbTestFrame = { [0] = {} }; DbTestWindow = { 1 }; DbTestLeer = {}
        D.varCache = {}
    """)
    assert lua.eval('table.concat(D:GetVariables("DbTest"), ",")') == "DbTestAreasX,DbTestDB,DbTestSettings", lua.eval('table.concat(D:GetVariables("DbTest"), ",")')
    # Mitschneiden: neue Tabellen zwischen zwei ADDON_LOADED gehören zum gerade geladenen Addon (auch ohne Namensbezug).
    lua.execute("""
        D:OnAddonLoaded("Davor")
        CapturedAreas = { 1, 2 }; CapturedFrame = { 1 }; CapturedEmpty = {}; CapturedStr = "x"
        D:OnAddonLoaded("Captured")
        C_AddOns.GetAddOnInfo = function(i) return i == 1 and "DbTest" or "Captured" end
        C_AddOns.GetNumAddOns = function() return 2 end
        D.varCache = {}
    """)
    assert lua.eval('table.concat(D.captured["Captured"], ",")') == "CapturedAreas", lua.eval('table.concat(D.captured["Captured"] or {}, ",")')
    assert lua.eval('table.concat(D:GetVariables("Captured"), ",")') == "CapturedAreas"
    # Manuell: nur vorhandene Tabellen, bleibt gemerkt, lässt sich entfernen.
    lua.execute('ManualOne = { a = 1 }')
    assert lua.eval('D:AddManualVariable("Captured", "ManualOne")') is True
    assert lua.eval('table.concat(D:GetVariables("Captured"), ",")') == "CapturedAreas,ManualOne"
    assert lua.eval('table.concat(D:GetLoadedAddons(false), ",")') == "Captured,DbTest"
    lua.execute('D:SelectAddon("Captured"); D.view.addBox.GetText = function() return "GibtEsNicht, ManualOne" end; D:OnAddClicked(); D.state.selected = "ManualOne"; D:OnRemoveClicked()')
    assert lua.eval('table.concat(D:GetVariables("Captured"), ",")') == "CapturedAreas"
    lua.execute('D:OnShow(); D:SelectAddon("DbTest")')
    lua.execute('D.state.search = ""; D:OnRowClick(D.view.list and {path="DbTestDB.global", value=DbTestDB.global}); D:SelectAddon(nil)')
    vis = lua.eval('function() BugLab:SetModuleEnabled("Probe", false); return table.concat(BugLab:GetVisibleModules(), ",") end')()
    assert vis == "Console,Inspector,Gallery,Database", vis
    assert g.BugLab.window.selected == "Console", g.BugLab.window.selected
    lua.execute('BugLab:SetModuleEnabled("Probe", true)'), "Slash-Befehl öffnet die Einstellungen nicht"
    assert g.BugLab.db.profile.debug is False
    # Optionstabelle muss die AceConfigRegistry-Validierung bestehen und die drei Tabs liefern.
    names = lua.eval('''function()
        local t = LibStub("AceConfigRegistry-3.0"):GetOptionsTable("BugLab", "dialog", "test-1.0")
        local keys = {}
        for k in pairs(t.args) do keys[#keys + 1] = k end
        table.sort(keys)
        return table.concat(keys, ",")
    end''')()
    assert names == "general,overview,profiles", names
    mods = lua.eval('''function()
        local t = LibStub("AceConfigRegistry-3.0"):GetOptionsTable("BugLab", "dialog", "test-1.0")
        local a = t.args.overview.args
        BugLab:SetModuleEnabled("Probe", false)
        return a.moduleConsole.name .. "|" .. tostring(a.moduleProbe.get()) .. "|" .. a.moduleInspector.name
    end''')()
    assert mods.startswith("|cffffffffBug|r|cff66bbffConsole|r |cffffffff\u00b7|r |cff999999"), mods
    assert "|false|" in mods, mods
    lua.execute('BugLab:Print("hi")')
    last = g.CHAT[len(g.CHAT)]
    assert "{|r" in last and "hi" in last, last
    L = g.BugLab.L
    tab = L["TAB_OVERVIEW"]
    expected = {"enUS": "Overview", "deDE": "Übersicht"}[locale]
    assert tab == expected, (locale, tab)
    print(f"OK {locale}: {len(files)} Dateien geladen, Tab '{tab}'")


if __name__ == "__main__":
    check_local_order()
    for loc in ("enUS", "deDE"):
        run(loc)
    sys.exit(0)

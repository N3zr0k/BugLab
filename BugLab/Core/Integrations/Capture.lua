-- Meldungen von außen einsammeln, ohne dass das Fremdaddon BugLab kennt:
--  1. Chatzeilen im Standard-Chatfenster (print, AddMessage), gefiltert durch einstellbare Muster (Standard: "debug"),
--  2. Lua-Fehler und blockierte Aktionen (Taint), über BugGrabber oder einen eigenen Fehlerhandler,
--  3. Debug-Methoden fremder Addons ("Adapter"), die per hooksecurefunc mitgelesen werden.
-- Alles landet über BugLab:Log in der Historie. Zeilen, die schon über die API kamen, werden nicht doppelt aufgenommen.
local BugLab = _G.BugLab
local L = BugLab.L

local RECENT_SECONDS = 3 -- so lange gilt eine API-Zeile als "gerade gemeldet"
local RECENT_MAX = 200
local MIN_COMPARE = 4 -- kürzere Texte werden nur bei Gleichheit als Doppelung erkannt
local STACK_LINES = 6

-- Hilfen ----------------------------------------------------------------------------------------------------------

-- Retail (12.x) kennt "geheime" Werte (Taint-Schutz): Text daraus lässt sich nicht lesen, vergleichen oder zerlegen, jeder
-- Zugriff wirft einen Fehler. Solche Zeilen werden nie eingesammelt.
local issecret = _G.issecretvalue
local function IsSecret(value)
    return issecret ~= nil and issecret(value) == true
end

-- Farbcodes, Texturen und Links entfernen, damit Filter und Vergleich nur den sichtbaren Text sehen.
local function Plain(text)
    text = tostring(text)
    text = text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", ""):gsub("|H.-|h(.-)|h", "%1")
    return text
end
BugLab.PlainText = Plain

-- Zeilen, die BugLab selbst ins Standard-Chatfenster schreibt, laufen hierüber und werden nicht eingesammelt.
function BugLab:ChatPrint(text)
    self.chatPrinting = true
    local ok, err = pcall(DEFAULT_CHAT_FRAME.AddMessage, DEFAULT_CHAT_FRAME, text)
    self.chatPrinting = false
    if not ok then error(err, 0) end
end

-- Erkennung von Doppelungen -----------------------------------------------------------------------------------------

local recent = {} -- { t = Zeit, s = kleingeschriebener Klartext } der zuletzt über die API gemeldeten Zeilen

-- Wird von AddEntry für jede Zeile gerufen, die nicht selbst aus dem Einsammeln stammt.
function BugLab:NoteApiLine(text)
    if self.capturing or IsSecret(text) then return end
    local now = GetTime()
    recent[#recent + 1] = { t = now, s = Plain(text):lower() }
    while recent[1] and (now - recent[1].t > RECENT_SECONDS or #recent > RECENT_MAX) do table.remove(recent, 1) end
end

local function SeenViaApi(plainLower)
    local now = GetTime()
    for i = #recent, 1, -1 do
        local r = recent[i]
        if now - r.t > RECENT_SECONDS then break end
        if r.s == plainLower then return true end
        if #r.s >= MIN_COMPARE and #plainLower >= MIN_COMPARE
            and (plainLower:find(r.s, 1, true) or r.s:find(plainLower, 1, true)) then
            return true
        end
    end
    return false
end

-- Filter -------------------------------------------------------------------------------------------------------------
-- Eine Zeile je Filter. Ohne Präfix: Textteil, Groß-/Kleinschreibung egal. "lua:" = Lua-Muster (Groß-/Kleinschreibung
-- zählt). Ein "-" davor schließt Treffer aus (z. B. "-debugprofile"). Leere Zeilen und "#" am Anfang werden ignoriert.

local compiled = {}

local function Compile(text)
    local cached = compiled[text]
    if cached then return cached end
    local list = { include = {}, exclude = {} }
    for line in tostring(text or ""):gmatch("[^\r\n]+") do
        line = line:match("^%s*(.-)%s*$")
        if line ~= "" and line:sub(1, 1) ~= "#" then
            local target = list.include
            if line:sub(1, 1) == "-" then target, line = list.exclude, line:sub(2) end
            if line:sub(1, 4):lower() == "lua:" then
                target[#target + 1] = { pattern = line:sub(5) }
            elseif line ~= "" then
                target[#target + 1] = { plain = line:lower() }
            end
        end
    end
    compiled[text] = list
    return list
end

local function Hits(entries, plain, lower)
    for _, f in ipairs(entries) do
        if f.plain then
            if lower:find(f.plain, 1, true) then return true end
        elseif f.pattern then
            local ok, found = pcall(string.find, plain, f.pattern)
            if ok and found then return true end
        end
    end
    return false
end

-- true, wenn die Zeile zu einem Einschlussfilter passt und zu keinem Ausschlussfilter.
function BugLab:MatchesCaptureFilter(line, filterText)
    local plain = Plain(line)
    local lower = plain:lower()
    local list = Compile(filterText or (self.db and self.db.profile.capture.filters) or "debug")
    return Hits(list.include, plain, lower) and not Hits(list.exclude, plain, lower)
end

-- Quelle und Text aus einer Chatzeile lesen: "[Addon] Text", "<Addon> Text" oder "Addon: Text"; sonst Quelle "Chat".
function BugLab:SplitChatLine(line)
    local plain = Plain(line):gsub("^%s*%[?%d%d:%d%d:?%d*%]?%s*", "") -- Uhrzeit (z. B. von Prat) abschneiden
    local source, rest = plain:match("^%[([^%]]+)%]%s*(.*)$")
    if not source then source, rest = plain:match("^<([^>]+)>%s*(.*)$") end
    if not source then source, rest = plain:match("^([%w_%-%.]+):%s+(.*)$") end
    if source and #source <= 40 and rest ~= "" then return source, rest end
    return "Chat", plain
end

-- 1. Chatzeilen ---------------------------------------------------------------------------------------------------

function BugLab:OnChatLine(msg)
    local cfg = self.db and self.db.profile.capture
    if not cfg or not cfg.chat or self.chatPrinting or self.capturing then return end
    if type(msg) ~= "string" or IsSecret(msg) then return end
    if not self:MatchesCaptureFilter(msg, cfg.filters) then return end
    local source, text = self:SplitChatLine(msg)
    if text == "" or SeenViaApi(Plain(msg):lower()) or SeenViaApi(text:lower()) then return end
    self.capturing = true
    pcall(self.Log, self, source, text, "DEBUG")
    self.capturing = false
end

-- 2. Lua-Fehler und Taint -----------------------------------------------------------------------------------------

-- err: { message, stack } (Form des BugGrabber-Eintrags). Quelle ist das Addon aus dem Pfad, sonst "Lua".
function BugLab:OnLuaError(err)
    if self.capturing or type(err) ~= "table" or IsSecret(err.message) or IsSecret(err.stack) then return end
    local message = tostring(err.message or "?"):gsub("|", "||")
    local source = message:match("AddOns[\\/]([^\\/:]+)") or tostring(err.stack or ""):match("AddOns[\\/]([^\\/:]+)") or "Lua"
    self.capturing = true
    pcall(function()
        self:Log(source, message, "ERROR")
        local shown = 0
        for line in tostring(err.stack or ""):gmatch("[^\r\n]+") do
            if shown >= STACK_LINES then break end
            self:AddEntry(source, "  " .. line:gsub("|", "||"), "DEBUG")
            shown = shown + 1
        end
    end)
    self.capturing = false
end

function BugLab:OnActionBlocked(event, addon, func)
    local cfg = self.db and self.db.profile.capture
    if not cfg or not cfg.errors or self.capturing then return end
    local key = event == "ADDON_ACTION_FORBIDDEN" and "CAPTURE_FORBIDDEN" or "CAPTURE_BLOCKED"
    self.capturing = true
    pcall(self.Log, self, tostring(addon or "?"), L[key]:format(tostring(func or "?")), "WARN")
    self.capturing = false
end

local function SetupErrorCapture(self)
    local function handle(err)
        local cfg = BugLab.db and BugLab.db.profile.capture
        if cfg and cfg.errors then BugLab:OnLuaError(err) end
    end
    local grabber = _G.BugGrabber
    if type(grabber) == "table" and type(grabber.RegisterCallback) == "function" then
        -- Mit BugGrabber nur dessen Rückruf nutzen: zwei Fehlerhandler würden sich gegenseitig überschreiben.
        local owner = {}
        pcall(grabber.RegisterCallback, owner, "BugGrabber_BugGrabbed", function(...)
            for i = 1, select("#", ...) do
                local v = select(i, ...)
                if type(v) == "table" then return handle(v) end
            end
        end)
    elseif geterrorhandler and seterrorhandler then
        local previous = geterrorhandler()
        seterrorhandler(function(msg)
            handle({ message = tostring(msg), stack = debugstack and debugstack(3, STACK_LINES, 0) or nil })
            return previous(msg)
        end)
    end
    self:RegisterEvent("ADDON_ACTION_BLOCKED", "OnActionBlocked")
    self:RegisterEvent("ADDON_ACTION_FORBIDDEN", "OnActionBlocked")
end

-- 3. Adapter für fremde Logger ------------------------------------------------------------------------------------
-- Eine Zeile je Adapter: "Tabelle:Methode [STUFE]" oder "Tabelle.Methode [STUFE]", z. B. "MeinAddon:Debug DEBUG".
-- Die Tabelle ist ein globaler Name (auch "A.B"); Quelle in BugLab ist ihr erster Teil. Ist das Addon noch nicht geladen,
-- wird beim nächsten ADDON_LOADED erneut versucht.

local hooked = {} -- Schlüssel -> true, sobald gehookt
local active = {} -- Schlüssel -> Konfiguration; fällt eine Zeile weg, wird sie stumm (Hooks lassen sich nicht lösen)
local waiting = {}

local function Resolve(path)
    local value = _G
    for part in path:gmatch("[^%.]+") do
        if type(value) ~= "table" then return nil end
        value = value[part]
    end
    return type(value) == "table" and value or nil
end

local function Format(owner, ...)
    local n = select("#", ...)
    local first = ...
    local startAt = (not IsSecret(first) and first == owner) and 2 or 1 -- bei ":"-Aufrufen kommt die Tabelle als erstes Argument
    local args = {}
    for i = startAt, n do
        local v = select(i, ...)
        -- Geheime Werte nicht anfassen (würden einen Fehler werfen); stattdessen ein Platzhalter.
        args[#args + 1] = IsSecret(v) and "<secret>" or tostring(v)
    end
    if #args > 1 and args[1]:find("%%") then
        local ok, text = pcall(string.format, unpack(args))
        if ok then return text end
    end
    return table.concat(args, " ")
end

local function TryHook(key, cfg)
    if hooked[key] then return true end
    local owner = Resolve(cfg.target)
    if not (owner and type(owner[cfg.method]) == "function") then return false end
    hooked[key] = true
    hooksecurefunc(owner, cfg.method, function(...)
        if not active[key] or BugLab.capturing then return end
        local okFormat, text = pcall(Format, owner, ...)
        if not okFormat or text == "" then return end
        BugLab.capturing = true
        pcall(BugLab.Log, BugLab, cfg.source, text, cfg.level)
        BugLab.capturing = false
    end)
    return true
end

-- Für andere Addons und die Einstellungen: meldet die Methode target.method als Quelle source.
function BugLab:HookLogger(source, target, method, level)
    local key = target .. ":" .. method
    local cfg = { source = tostring(source), target = target, method = method, level = level or "DEBUG" }
    active[key] = cfg
    if not TryHook(key, cfg) then waiting[key] = cfg end
    return key
end

-- Liest die Adapterzeilen der Einstellungen und passt Hooks an.
function BugLab:ApplyAdapters()
    local cfg = self.db and self.db.profile.capture
    for key in pairs(active) do if active[key].fromOptions then active[key] = nil end end
    for key, entry in pairs(waiting) do if entry.fromOptions then waiting[key] = nil end end
    if not cfg then return end
    for line in tostring(cfg.adapters or ""):gmatch("[^\r\n]+") do
        local target, method, level = line:match("^%s*([%w_%.]+)[:%.]([%w_]+)%s*(%a*)%s*$")
        if target and not line:match("^%s*#") then
            local key = self:HookLogger(target:match("^[^%.]+"), target, method, level ~= "" and level:upper() or "DEBUG")
            if active[key] then active[key].fromOptions = true end
            if waiting[key] then waiting[key].fromOptions = true end
        end
    end
end

local function RetryWaiting()
    for key, cfg in pairs(waiting) do
        if TryHook(key, cfg) then waiting[key] = nil end
    end
end

-- Start ---------------------------------------------------------------------------------------------------------------

function BugLab:SetupCapture()
    if self.captureSetup then return end
    self.captureSetup = true
    if DEFAULT_CHAT_FRAME and hooksecurefunc then
        hooksecurefunc(DEFAULT_CHAT_FRAME, "AddMessage", function(_, msg)
            -- Nie einen Fehler in den Aufrufer zurückgeben: das Chatfenster gehört dem Spiel.
            pcall(BugLab.OnChatLine, BugLab, msg)
        end)
    end
    SetupErrorCapture(self)
    self:RegisterEvent("ADDON_LOADED", RetryWaiting)
    self:ApplyAdapters()
end

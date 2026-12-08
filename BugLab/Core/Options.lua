local BugLab = _G.BugLab
local L = BugLab.L

-- Pro Modul ein Haken; die Beschreibung folgt hinter einem weißen Mittelpunkt in derselben Zeile.
local function AddModuleOptions(args)
    for i, name in ipairs(BugLab.MODULES) do
        args["module" .. name] = {
            type = "toggle", order = 10 + i, width = "full",
            name = BugLab:ModuleName(name) .. " |cffffffff·|r |cff999999" .. L["MODULE_" .. name:upper() .. "_DESC"] .. "|r",
            desc = L["MODULE_ENABLE_DESC"],
            get = function() return BugLab:IsModuleEnabled(name) end,
            set = function(_, v) BugLab:SetModuleEnabled(name, v) end,
        }
    end
end

local function GetOptions()
    local options = {
        type = "group",
        name = BugLab.NAME_COLORED,
        childGroups = "tab",
        args = {
            overview = {
                type = "group",
                name = L["TAB_OVERVIEW"],
                order = 1,
                args = {
                    version = {
                        type = "description", order = 2,
                        name = function() return "|cff999999" .. L["VERSION"] .. ":|r " .. BugLab:FormatVersion() end,
                    },
                    author = {
                        type = "description", order = 3,
                        name = function() return "|cff999999" .. L["AUTHOR"] .. ":|r " .. (BugLab:GetMeta("Author") or "?") .. "\n" end,
                    },
                    modulesHeader = { type = "header", order = 4, name = L["MODULES"] },
                },
            },
            general = {
                type = "group",
                name = L["TAB_GENERAL"],
                order = 2,
                args = {
                    debug = {
                        type = "toggle", order = 1, width = "full",
                        name = L["OPT_DEBUG"], desc = L["OPT_DEBUG_DESC"],
                        get = function() return BugLab.db.profile.debug end,
                        set = function(_, v)
                            BugLab.db.profile.debug = v
                            LibStub("AceConfigRegistry-3.0"):NotifyChange("BugLab")
                        end,
                    },
                    clearAll = {
                        type = "execute", order = 2, width = "double",
                        name = L["OPT_CLEAR_ALL"], desc = L["OPT_CLEAR_ALL_DESC"],
                        confirm = true, confirmText = L["OPT_CLEAR_ALL_CONFIRM"],
                        hidden = function() return not BugLab.db.profile.debug end,
                        func = function()
                            local removed = BugLab:ClearAllHistory()
                            local console = BugLab:GetModule("Console", true)
                            if console and console.RefreshHistory and console.view then console:RefreshHistory() end
                            BugLab:Print(L["OPT_CLEAR_ALL_DONE"]:format(removed))
                        end,
                    },
                    reloadHotkey = {
                        type = "toggle", order = 3, width = "full",
                        name = L["OPT_RELOAD"], desc = L["OPT_RELOAD_DESC"],
                        get = function() return BugLab.db.profile.reloadHotkey end,
                        set = function(_, v) BugLab.db.profile.reloadHotkey = v end,
                    },
                    historyDays = {
                        type = "range", order = 4, width = "double", min = 1, max = 365, step = 1,
                        name = L["OPT_HISTORY"], desc = L["OPT_HISTORY_DESC"],
                        get = function() return BugLab.db.profile.historyDays end,
                        set = function(_, v)
                            BugLab.db.profile.historyDays = v
                            BugLab:PruneHistory(); BugLab:PruneHistory(nil, "probe")
                        end,
                    },
                    logRateLimit = {
                        type = "range", order = 5, width = "double", min = 0, max = 200, step = 5,
                        name = L["OPT_RATE"], desc = L["OPT_RATE_DESC"],
                        get = function() return BugLab.db.profile.logRateLimit end,
                        set = function(_, v) BugLab.db.profile.logRateLimit = v end,
                    },
                    chatFontConsole = {
                        type = "range", order = 6, width = "double", min = 8, max = 24, step = 1,
                        name = L["OPT_CHAT_FONT_CONSOLE"], desc = L["OPT_CHAT_FONT_DESC"],
                        get = function() return BugLab.db.profile.chatFontSize.console end,
                        set = function(_, v) BugLab:SetChatFontSize("console", v) end,
                    },
                    chatFontProbe = {
                        type = "range", order = 7, width = "double", min = 8, max = 24, step = 1,
                        name = L["OPT_CHAT_FONT_PROBE"], desc = L["OPT_CHAT_FONT_DESC"],
                        get = function() return BugLab.db.profile.chatFontSize.probe end,
                        set = function(_, v) BugLab:SetChatFontSize("probe", v) end,
                    },
                    inspectBlizzard = {
                        type = "toggle", order = 8, width = "full",
                        name = L["OPT_INSPECT_BLIZZARD"], desc = L["OPT_INSPECT_BLIZZARD_DESC"],
                        get = function() return BugLab.db.profile.inspectBlizzard end,
                        set = function(_, v) BugLab.db.profile.inspectBlizzard = v end,
                    },
                    captureHeader = { type = "header", order = 20, name = L["OPT_CAPTURE_HEADER"] },
                    captureErrors = {
                        type = "toggle", order = 21, width = "full",
                        name = L["OPT_CAPTURE_ERRORS"], desc = L["OPT_CAPTURE_ERRORS_DESC"],
                        get = function() return BugLab.db.profile.capture.errors end,
                        set = function(_, v) BugLab.db.profile.capture.errors = v end,
                    },
                    captureChat = {
                        type = "toggle", order = 22, width = "full",
                        name = L["OPT_CAPTURE_CHAT"], desc = L["OPT_CAPTURE_CHAT_DESC"],
                        get = function() return BugLab.db.profile.capture.chat end,
                        set = function(_, v) BugLab.db.profile.capture.chat = v end,
                    },
                    captureFilters = {
                        type = "input", multiline = 4, order = 23, width = "full",
                        name = L["OPT_CAPTURE_FILTERS"], desc = L["OPT_CAPTURE_FILTERS_DESC"],
                        disabled = function() return not BugLab.db.profile.capture.chat end,
                        get = function() return BugLab.db.profile.capture.filters end,
                        set = function(_, v) BugLab.db.profile.capture.filters = v end,
                    },
                    captureAdapters = {
                        type = "input", multiline = 4, order = 24, width = "full",
                        name = L["OPT_CAPTURE_ADAPTERS"], desc = L["OPT_CAPTURE_ADAPTERS_DESC"],
                        get = function() return BugLab.db.profile.capture.adapters end,
                        set = function(_, v)
                            BugLab.db.profile.capture.adapters = v
                            BugLab:ApplyAdapters()
                        end,
                    },
                    minimap = {
                        type = "toggle", order = 2, width = "full",
                        name = L["OPT_MINIMAP"], desc = L["OPT_MINIMAP_DESC"],
                        get = function() return not BugLab.db.profile.minimap.hide end,
                        set = function(_, v) BugLab:SetMinimapButtonShown(v) end,
                    },
                },
            },
        },
    }
    AddModuleOptions(options.args.overview.args)
    return options
end

function BugLab:SetupOptions()
    local opts = GetOptions()
    opts.args.profiles = LibStub("AceDBOptions-3.0"):GetOptionsTable(self.db)
    opts.args.profiles.name = L["TAB_PROFILES"]
    opts.args.profiles.order = 3

    LibStub("AceConfig-3.0"):RegisterOptionsTable("BugLab", opts)
    local dialog = LibStub("AceConfigDialog-3.0")
    dialog:AddToBlizOptions("BugLab", self.OPTIONS_NAME)
    local group = dialog.BlizOptions.BugLab and dialog.BlizOptions.BugLab.BugLab
    if group then self:BuildPanelHeader(group) end
end

local HEADER_LOGO_SIZE, HEADER_HEIGHT = 64, 84

-- Kopfbereich des Panels: Logo links, Name (Titelgröße) und graue Beschreibung rechts daneben.
-- AceConfigDialog setzt den Panel-Titel bei jedem Öffnen neu, daher wird SetTitle der Gruppe ersetzt:
-- kein Standardtitel, der Inhalt beginnt unter dem eigenen Kopf.
function BugLab:BuildPanelHeader(group)
    local frame = group.frame
    local logo = frame:CreateTexture(nil, "ARTWORK")
    logo:SetSize(HEADER_LOGO_SIZE, HEADER_LOGO_SIZE)
    logo:SetPoint("TOPLEFT", 10, -10)
    logo:SetTexture(self.MEDIA_PATH .. "BugLab_Logo_Outlined_128")

    local title = frame:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    title:SetPoint("TOPLEFT", logo, "TOPRIGHT", 10, -8)
    title:SetText(self.NAME_COLORED)

    local tagline = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    tagline:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -4)
    tagline:SetTextColor(unpack(self.COLORS.LIGHTGRAY_FONT_COLOR))
    tagline:SetText(L["SLOGAN"])

    group.SetTitle = function(widget)
        widget.label:SetText("")
        widget.content:ClearAllPoints()
        widget.content:SetPoint("TOPLEFT", 10, -HEADER_HEIGHT)
        widget.content:SetPoint("BOTTOMRIGHT", -10, 10)
    end
    group:SetTitle()
end

function BugLab:OpenOptions()
    if Settings and Settings.OpenToCategory then
        -- Ace merkt sich die Kategorie-ID je nach Client unter dem Namen oder einer Nummer.
        local dialog = LibStub("AceConfigDialog-3.0")
        Settings.OpenToCategory(dialog.BlizOptionsIDMap[self.OPTIONS_NAME] or self.OPTIONS_NAME)
    else
        LibStub("AceConfigDialog-3.0"):Open("BugLab")
    end
end

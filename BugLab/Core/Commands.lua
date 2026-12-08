local BugLab = _G.BugLab
local L = BugLab.L

-- Bewusst nur wenige Befehle; weitere Funktionen hängen am Fenster.
function BugLab:SetupCommands()
    self:RegisterChatCommand("buglab", "OnSlashCommand")
    self:RegisterChatCommand("bl", "OnSlashCommand")
end

function BugLab:OnSlashCommand(input)
    local cmd = (input or ""):lower():match("^%s*(.-)%s*$")
    local probeArgs = (input or ""):match("^%s*[Pp][Rr][Oo][Bb][Ee]%s*(.*)$")
    if probeArgs then
        self:HandleProbeCommand(probeArgs)
    elseif cmd == "help" or cmd == "hilfe" then
        self:PrintHelp()
    elseif cmd == "pick" then
        local inspector = self:GetModule("Inspector", true)
        if inspector and inspector:IsEnabled() then inspector:StartPick(true) end
    else
        self:ToggleWindow()
    end
end

function BugLab:PrintHelp()
    self:Print(L["HELP_HEADER"])
    BugLab:ChatPrint("  |cff66bbff/buglab|r, |cff66bbff/bl|r |cff999999- " .. L["HELP_WINDOW"] .. "|r")
    BugLab:ChatPrint("  |cff66bbff/buglab pick|r |cff999999- " .. L["HELP_PICK"] .. "|r")
    BugLab:ChatPrint("  |cff66bbff/buglab probe|r |cff999999- " .. L["HELP_PROBE"] .. "|r")
    BugLab:ChatPrint("  |cff66bbff/buglab help|r, |cff66bbff/buglab hilfe|r |cff999999- " .. L["HELP_HELP"] .. "|r")
end

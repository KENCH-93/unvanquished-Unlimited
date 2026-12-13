--[[
	Shared logic of the build panels (ui/human_build.rml and ui/alien_build.rml).

	Public globals (called from the .rml event attributes):
		BuildMenu_Show(document, team)
		BuildMenu_HandleKey(event, document, team)
		BuildMenu_Click(document, team, pos)
		BuildMenu_Hover(document, team, pos)
		BuildMenu_SetTab(document, team, n)
		BuildMenu_State   -- per-document state, keyed by document id

	team is "human" or "alien". Everything else is local.
	This file is executed once per document that includes it, in the same Lua state:
	the state table is therefore created with "or {}" so that loading the second
	document does not wipe the first one's state.
]]--

BuildMenu_State = BuildMenu_State or {}

local BM_COLUMNS  = 5    -- tile grid columns (arrow-key navigation)
local BM_MAX_KEYS = 10   -- only the first 10 items of a tab get a number key (1..9, 0)

-- Datasource columns (the order matters: see the F_* indexes below).
local BM_FIELDS = "icon,name,description,cost,availability,cmdName,unlockThreshold,momentum,budgetAvailable,budgetTotal"
local F_ICON, F_NAME, F_DESC, F_COST, F_AVAIL, F_CMD, F_THRESHOLD, F_MOMENTUM, F_BP_AVAIL, F_BP_TOTAL = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10

-- User-visible strings built from Lua (not extracted for translation).
local BM_TEXT = {
	available      = "Available",
	expensive      = "Not enough BP (need %s, have %s)",
	locked         = "Unlocks at %s momentum (team: %s)",
	locked_unknown = "Locked",
	disabled       = "Disabled on this server",
	bp_unit        = "BP",
}

-- Valid values of the datasource "availability" field. Anything else is shown as locked.
local BM_KNOWN = { available = true, expensive = true, locked = true, disabled = true }

-- Category tables. Order = display order of tabs and of tiles inside a tab.
-- Keep at most 10 items per category (number keys). A cmdName that is not listed
-- here is appended to the LAST category; empty categories are not displayed.
-- cmdNames are the exact names of bg_buildableNameList (src/shared/bg_misc.cpp).
local BM_TEAMS = {
	human = {
		doc    = "human_build",
		source = "humanBuildList",
		categories = {
			{ label = "Base",         items = { "reactor", "repeater", "telenode", "drill", "arm", "medistat" } },
			{ label = "Defense",      items = { "mgturret", "rocketpod", "tesla" } },
			{ label = "Construction", items = { "crate", "container", "pillar", "plank", "brickh", "flagh", "springboard" } },
		},
	},
	alien = {
		doc    = "alien_build",
		source = "alienBuildList",
		categories = {
			{ label = "Base",    items = { "overmind", "eggpod", "leech", "booster" } },
			{ label = "Defense", items = { "barricade", "acid_tube", "trapper", "hive", "spiker", "spike_trap" } },
			{ label = "Decor",   items = { "springboard_alien", "bridge", "bamboo", "bricka", "bush", "flower", "grass", "rock", "tree", "flaga" } },
		},
	},
}

local function BM_OrDash(s)
	if s == nil or s == "" then return "-" end
	return s
end

local function BM_ParseItem(row, rowIndex)
	local availability = row[F_AVAIL]
	if not BM_KNOWN[availability] then availability = "locked" end
	return {
		row          = rowIndex,            -- index in the datasource (for the re-read on click)
		icon         = row[F_ICON],
		name         = row[F_NAME],
		description  = row[F_DESC],
		cost         = row[F_COST],
		availability = availability,
		cmdName      = row[F_CMD],
		threshold    = row[F_THRESHOLD],    -- strings, kept as received
		momentum     = row[F_MOMENTUM],
	}
end

-- Reads the datasource once and builds the state: visible tabs, budget, selection.
local function BM_Collect(team)
	local def = BM_TEAMS[team]
	CDataSource.Build(def.source, "default")
	local rows = CDataSource.Read(def.source, "default", BM_FIELDS) or {}

	local rowOf = {}
	for i, row in ipairs(rows) do
		rowOf[row[F_CMD]] = i
	end

	local used = {}
	local tabs = {}
	for _, cat in ipairs(def.categories) do
		local items = {}
		for _, cmd in ipairs(cat.items) do
			local i = rowOf[cmd]
			if i then
				items[#items + 1] = BM_ParseItem(rows[i], i)
				used[i] = true
			end
		end
		tabs[#tabs + 1] = { label = cat.label, items = items }
	end

	-- Unknown buildables go to the last category.
	local last = tabs[#tabs]
	for i, row in ipairs(rows) do
		if not used[i] then
			last.items[#last.items + 1] = BM_ParseItem(row, i)
		end
	end

	-- Hide empty categories.
	local visible = {}
	for _, tab in ipairs(tabs) do
		if #tab.items > 0 then
			visible[#visible + 1] = tab
		end
	end

	local first = rows[1]
	return {
		team    = team,
		tabs    = visible,
		tab     = 0,
		sel     = 0,
		bpAvail = first and BM_OrDash(first[F_BP_AVAIL]) or "-",
		bpTotal = first and BM_OrDash(first[F_BP_TOTAL]) or "-",
	}
end

local function BM_StateIcon(availability)
	if availability == "locked" or availability == "disabled" then
		-- Padlock icon (FontAwesome U+F023)
		return '<icon class="bm-state">\xEF\x80\xA3</icon>'
	elseif availability == "expensive" then
		-- Money icon (FontAwesome U+F0D6)
		return '<icon class="bm-state">\xEF\x83\x96</icon>'
	end
	return ""
end

local function BM_TileRml(team, pos, item)
	local key = ""
	if pos <= BM_MAX_KEYS then
		key = string.format('<span class="bm-key">%d</span>', pos % 10)
	end
	return string.format(
		'<div id="bm_tile_%d" class="bm-tile %s" onclick="BuildMenu_Click(document,\'%s\',%d)" onmouseover="BuildMenu_Hover(document,\'%s\',%d)">%s%s<img src="/%s"/><div class="bm-name">%s</div><div class="bm-cost">%s %s</div></div>',
		pos, item.availability, team, pos, team, pos,
		key, BM_StateIcon(item.availability), item.icon, item.name, item.cost, BM_TEXT.bp_unit)
end

local function BM_RenderTabs(document, team, st)
	local parts = {}
	for i, tab in ipairs(st.tabs) do
		parts[#parts + 1] = string.format(
			'<div id="bm_tab_%d" class="bm-tab" onclick="BuildMenu_SetTab(document,\'%s\',%d)">%s&nbsp;<span class="bm-count">(%d)</span></div>',
			i, team, i, tab.label, #tab.items)
	end
	document:GetElementById("bm_tabs").inner_rml = table.concat(parts)
end

local function BM_RenderGrid(document, team, st)
	local parts = {}
	for pos, item in ipairs(st.tabs[st.tab].items) do
		parts[#parts + 1] = BM_TileRml(team, pos, item)
	end
	document:GetElementById("bm_grid").inner_rml = table.concat(parts)
end

-- Returns the status CSS class ("ok" | "bad" | "muted") and its text.
local function BM_Status(st, item)
	local a = item.availability
	if a == "available" then
		return "ok", BM_TEXT.available
	elseif a == "expensive" then
		return "bad", string.format(BM_TEXT.expensive, item.cost, st.bpAvail)
	elseif a == "disabled" then
		return "muted", BM_TEXT.disabled
	end
	-- "locked"
	if (tonumber(item.threshold) or 0) > 0 then
		return "muted", string.format(BM_TEXT.locked, item.threshold, BM_OrDash(item.momentum))
	end
	return "muted", BM_TEXT.locked_unknown
end

local function BM_ClearDetails(document)
	document:GetElementById("bm_d_name").inner_rml = ""
	document:GetElementById("bm_d_cost").inner_rml = ""
	document:GetElementById("bm_d_status").inner_rml = ""
	document:GetElementById("bm_d_desc").inner_rml = ""
end

local function BM_RenderDetails(document, st, item)
	document:GetElementById("bm_d_name").inner_rml = item.name
	document:GetElementById("bm_d_cost").inner_rml = item.cost .. " " .. BM_TEXT.bp_unit
	local cls, text = BM_Status(st, item)
	local status = document:GetElementById("bm_d_status")
	status.inner_rml = text
	status:SetClass("ok", cls == "ok")
	status:SetClass("bad", cls == "bad")
	status:SetClass("muted", cls == "muted")
	document:GetElementById("bm_d_desc").inner_rml = item.description
end

-- Highlights tile #pos of the current tab and shows its details.
local function BM_Select(document, st, pos)
	local items = st.tabs[st.tab].items
	if pos < 1 or pos > #items or pos == st.sel then return end
	local old = document:GetElementById("bm_tile_" .. st.sel)
	if old then old:SetClass("selected", false) end
	st.sel = pos
	local tile = document:GetElementById("bm_tile_" .. pos)
	if tile then tile:SetClass("selected", true) end
	BM_RenderDetails(document, st, items[pos])
end

function BuildMenu_SetTab(document, team, n)
	local def = BM_TEAMS[team]
	local st = def and BuildMenu_State[def.doc]
	if not st or n < 1 or n > #st.tabs then return end
	for i = 1, #st.tabs do
		local tab = document:GetElementById("bm_tab_" .. i)
		if tab then tab:SetClass("active", i == n) end
	end
	st.tab = n
	st.sel = 0
	BM_RenderGrid(document, team, st)
	BM_Select(document, st, 1)
end

function BuildMenu_Show(document, team)
	local def = BM_TEAMS[team]
	if not def then return end
	local st = BM_Collect(team)
	BuildMenu_State[def.doc] = st
	document:GetElementById("bm_bp_avail").inner_rml = st.bpAvail
	document:GetElementById("bm_bp_total").inner_rml = st.bpTotal
	BM_RenderTabs(document, team, st)
	if #st.tabs > 0 then
		BuildMenu_SetTab(document, team, 1)
	else
		document:GetElementById("bm_grid").inner_rml = ""
		BM_ClearDetails(document)
	end
end

function BuildMenu_Hover(document, team, pos)
	local def = BM_TEAMS[team]
	local st = def and BuildMenu_State[def.doc]
	if not st or st.tab < 1 then return end
	BM_Select(document, st, pos)
end

-- Builds the item #pos of the current tab if the server still says it is available.
function BuildMenu_Click(document, team, pos)
	local def = BM_TEAMS[team]
	local st = def and BuildMenu_State[def.doc]
	if not st or st.tab < 1 then return end
	local item = st.tabs[st.tab].items[pos]
	if not item then return end

	-- Fresh availability (the budget/momentum may have changed since the menu was opened): one Build + one Read.
	CDataSource.Build(def.source, "default")
	local rows = CDataSource.Read(def.source, "default", "availability,cmdName")
	local row = rows and rows[item.row]
	if row and row[2] == item.cmdName and row[1] == "available" then
		Cmd.exec("build " .. item.cmdName)
		Events.pushcmd("hide " .. def.doc)
	end
end

function BuildMenu_HandleKey(event, document, team)
	local def = BM_TEAMS[team]
	local st = def and BuildMenu_State[def.doc]
	local kid = rmlui.key_identifier
	local key = event.parameters["key_identifier"]

	-- Digits: 1..9 -> item 1..9, 0 -> item 10 (of the current tab)
	local pos
	if key == kid["0"] then
		pos = 10
	elseif key >= kid["1"] and key <= kid["9"] then
		pos = key - kid["1"] + 1
	end
	if pos then
		BuildMenu_Click(document, team, pos)
		event:StopPropagation()
		return
	end

	-- Tab: next category (wraps)
	if key == kid.TAB then
		if st and #st.tabs > 0 then
			local nextTab = st.tab + 1
			if nextTab > #st.tabs then nextTab = 1 end
			BuildMenu_SetTab(document, team, nextTab)
		end
		event:StopPropagation()
		return
	end

	-- Arrows: move the highlight; Enter: build the highlighted item
	local delta
	if key == kid.LEFT then delta = -1
	elseif key == kid.RIGHT then delta = 1
	elseif key == kid.UP then delta = -BM_COLUMNS
	elseif key == kid.DOWN then delta = BM_COLUMNS
	end
	if delta then
		if st and st.tab > 0 then
			BM_Select(document, st, st.sel + delta)
		end
		event:StopPropagation()
		return
	end
	if key == kid.RETURN or key == kid.NUMPADENTER then
		if st and st.tab > 0 and st.sel > 0 then
			BuildMenu_Click(document, team, st.sel)
		end
		event:StopPropagation()
		return
	end

	-- Anything else: Escape handling from util.lua
	detectEscape(event, document)
end

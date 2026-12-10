local unicode = require("@neoc/unicode")
local backtick = string.char(96)

local text = { fold = unicode.fold }

function text.trim(value)
	return type(value) == "string" and value:match("^%s*(.-)%s*$") or ""
end

function text.within(value, limit)
	return type(value) == "string" and unicode.grapheme_count(value) <= limit
end

function text.title_error(title)
	if title == "" then return "A note needs a title." end
	if not text.within(title, 120) then return "A title is at most 120 characters." end
	if title:find("[%[%]|#%^]") then return "A title can’t have [ ] | # or ^ in it." end
	return nil
end

function text.truncate(value, length)
	if unicode.grapheme_count(value) <= length then return value end
	local parts = unicode.graphemes(value)
	return table.concat(parts, "", 1, length)
end

-- Only transform text outside fenced code and complete inline code spans.
local function segment(line, transform)
	local parts = {}
	local from = 1
	while true do
		local start, stop = line:find(backtick .. "+", from)
		if not start then
			table.insert(parts, (transform(line:sub(from))))
			break
		end
		local opening = line:sub(start, stop)
		local next_start, next_stop = line:find(backtick .. "+", stop + 1)
		while next_start and line:sub(next_start, next_stop) ~= opening do
			next_start, next_stop = line:find(backtick .. "+", next_stop + 1)
		end
		if not next_start then
			table.insert(parts, (transform(line:sub(from))))
			break
		end
		table.insert(parts, (transform(line:sub(from, start - 1))))
		table.insert(parts, line:sub(start, next_stop))
		from = next_stop + 1
	end
	return table.concat(parts)
end

local function markdown(value, transform)
	local open = nil
	local output = {}
	for line in (value .. "\n"):gmatch("([^\n]*)\n") do
		local fence = line:match("^%s*([" .. backtick .. "~]+)")
		if fence and #fence >= 3 and fence == string.rep(fence:sub(1, 1), #fence) then
			if not open then
				open = fence
			elseif open:sub(1, 1) == fence:sub(1, 1) and #fence >= #open then
				open = nil
			end
			table.insert(output, line)
		elseif open then
			table.insert(output, line)
		else
			table.insert(output, segment(line, transform))
		end
	end
	return table.concat(output, "\n")
end

local function link_title(link)
	return text.trim(link:match("^[^#|]+"))
end

function text.rewrite(value, old_title, new_title)
	local old = text.fold(old_title)
	return markdown(value, function(fragment)
		return fragment:gsub("%[%[(.-)%]%]", function(link)
			if text.fold(link_title(link)) ~= old then return nil end
			local _, tail = link:match("^([^#|]+)(.*)$")
			return "[[" .. new_title .. (tail or "") .. "]]"
		end)
	end)
end

function text.links_and_tags(value)
	local links, tags = {}, {}
	markdown(value, function(fragment)
		local rest = fragment:gsub("%[%[(.-)%]%]", function(link)
			local title = link_title(link)
			if title ~= "" then links[text.fold(title)] = true end
			return ""
		end):gsub("https?://%S+", "")
		for index, marker in rest:gmatch("()#([%w_/%-]+)") do
			if not marker:match("^%d+$") and (index == 1 or not rest:sub(index - 1, index - 1):match("[%w#/]")) then
				tags[text.fold(marker)] = true
			end
		end
		return fragment
	end)
	return links, tags
end

function text.excerpt(value, query)
	local first, fallback
	for line in (value .. "\n"):gmatch("([^\n]*)\n") do
		local trimmed = text.trim(line)
		if trimmed ~= "" then
			fallback = fallback or trimmed
			if not trimmed:match("^#+%s") then
				first = first or trimmed
				if query and text.fold(trimmed):find(query, 1, true) then
					first = trimmed
					break
				end
			end
		end
	end
	return text.truncate((first or fallback or ""):gsub("[*_~" .. backtick .. "]", ""):gsub("^#+%s*", ""), 160)
end

return text

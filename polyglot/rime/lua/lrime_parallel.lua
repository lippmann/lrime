-- Parallel candidate streams. A tone key changes this query, not the schema.
local M = {}
local canton_tone = "[!@#$%%^]"
local canton_only = "[%%^]"
local shared_tones = { ["!"] = "=", ["@"] = "6", ["#"] = "3", ["$"] = "4" }
local mandarin_tone = "[=3674]"
local zhuyin_only = "[012589,./;%-]"
local function component(env, ns)
  return Component.Translator(env.engine, "", ns)
end
function M.init(env)
  env.natural = component(env, "script_translator@translator")
  env.neighbor_natural = component(env, "script_translator@neighbor_natural")
  env.natural_tone = component(env, "script_translator@natural_tone")
  env.zhuyin = component(env, "script_translator@bpmf")
  env.cantonese = component(env, "script_translator@jyut")
  env.aux = component(env, "table_translator@zrm2000")
  env.english = component(env, "table_translator@english")
  env.japanese = component(env, "table_translator@nihongo-r")
end

local function iterator(component, input, seg)
  local stream = component and component:query(input, seg)
  if not stream then return function() end end
  local step, state, previous = stream:iter()
  return function()
    local candidate = step(state, previous)
    previous = candidate
    return candidate
  end
end

-- Only one accidental neighbouring letter, no edits to the composition.
-- For one syllable the ambiguity is high; for long strings the work expands.
local key_rows = { "qwertyuiop", "asdfghjkl", "zxcvbnm" }
local neighbors = {}
for row, letters in ipairs(key_rows) do
  for i = 1, #letters do
    local a, possible = letters:sub(i, i), {}
    for dy = -1, 1 do
      local adj = key_rows[row + dy] or ""
      for j = math.max(1, i - 1), math.min(#adj, i + 1) do
        if (dy == 0 and i ~= j) or (dy ~= 0 and i == j) then
          possible[#possible + 1] = { adj:sub(j, j), dy == 0 and 0 or 1 }
        end
      end
    end
    neighbors[a] = possible
  end
end

local function corrections(input, seg, env, toned, seen, limit)
  if not env.engine.context:get_option("lrime_neighbor") then return end
  if #input > 12 then return end
  local stripped = toned and input:gsub("[=634!@#$]", "") or input
  if #stripped < 4 or #stripped > 8 or #stripped % 2 ~= 0
      or not stripped:match("^[a-z]+$") then return end
  local options, found = {}, {}
  local component = toned and env.natural_tone or env.neighbor_natural
  local direct = toned and input:gsub("[!@#$]", shared_tones) or input
  local exact, exact_quality = {}, 0
  local source = iterator(component, direct, seg)
  for _ = 1, 8 do
    local c = source()
    if not c or c._end ~= seg._end then break end
    if c.type == "phrase" then
      exact[c.text] = true
      exact_quality = math.max(exact_quality, c.quality)
    end
  end
  -- Confident direct words do not need a correction strip at all.
  if exact_quality >= 0.0001 then return end
  for i = 1, #input do
    for _, alt in ipairs(neighbors[input:sub(i, i)] or {}) do
      local trial = input:sub(1, i - 1) .. alt[1] .. input:sub(i + 1)
      if toned then trial = trial:gsub("[!@#$]", shared_tones) end
      local c = iterator(component, trial, seg)()
      if c and c._end == seg._end and c.type == "phrase" and utf8.len(c.text) == #stripped / 2 then
        local key = c._end .. "\0" .. c.text
        local score = c.quality * (alt[2] == 0 and 1 or 0.72)
        if not exact[c.text] and score >= math.max(0.000008, exact_quality * 3)
            and not seen[key] and (not found[key] or found[key].score < score) then
          found[key] = { key = key, text = c.text, score = score, code = c.comment }
        end
      end
    end
  end
  for _, pair in pairs(found) do options[#options + 1] = pair end
  table.sort(options, function(a, b)
    if a.score ~= b.score then return a.score > b.score end
    if a.code ~= b.code then return a.code < b.code end
    return a.text < b.text
  end)
  for i = 1, math.min(limit, #options) do
    local row = options[i]
    seen[row.key] = true
    yield(Candidate("lrime_neighbor", seg.start, seg._end, row.text, row.code ~= "" and row.code or ""))
  end
end

local function interleave(components, input, seg, japanese, strict, raw_by_stream, add_corrections)
  local rows, first, seen = {}, {}, {}
  local has_full = false
  local function emit(c, i)
    if not c or (strict and has_full and c._end < seg._end) then return end
    local key = c._end .. "\0" .. c.text .. (japanese == i and "\0jp" or "")
    if japanese == i then
      c = ShadowCandidate(c, "lrime_japanese", c.text, c.comment)
    end
    if not seen[key] then
      seen[key] = true
      yield(c)
    end
  end
  for i, c in ipairs(components) do
    rows[i] = iterator(c, (raw_by_stream and raw_by_stream[i]) or input, seg)
    first[i] = rows[i]()
    if first[i] and first[i]._end == seg._end then has_full = true end
  end
  -- Promote one complete candidate from each phonetic decoder before
  -- prefixes/completions. Keep the auxiliary path available after them.
  for i = 1, #rows do
    local c = first[i]
    if c and c._end == seg._end and c.type ~= "sentence" and c.type ~= "completion" then
      emit(c, i)
    end
  end
  if japanese and first[japanese] and first[japanese]._end == seg._end
     and first[japanese].type ~= "completion"
     and (not first[1] or first[1].type == "sentence" or first[1]._end < seg._end) then
    -- Long, exact romaji words should keep their kanji and kana variants
    -- close together, ahead of unrelated Mandarin sentence guesses.
    for _ = 1, 4 do
      local c = rows[japanese]()
      if not c then break end
      if c._end ~= seg._end or c.type == "completion" then
        emit(c, japanese)
        break
      end
      emit(c, japanese)
    end
  end
  for i = 1, #rows do emit(first[i], i) end
  local has_exact_latin = japanese and (
    (first[japanese] and first[japanese]._end == seg._end and first[japanese].type ~= "completion")
    or (first[japanese - 1] and first[japanese - 1]._end == seg._end and first[japanese - 1].type ~= "completion")
  )
  if add_corrections and not has_exact_latin then add_corrections(seen) end
  repeat
    local pending = false
    for i = 1, #rows do
      local c = rows[i]()
      if c then pending = true; emit(c, i) end
    end
  until not pending
end

function M.func(input, seg, env)
  if input:find(canton_only) then
    for c in iterator(env.cantonese, input, seg) do yield(c) end
  elseif input:find(canton_tone) then
    -- All replacements are single-byte, so raw candidate boundaries and
    -- selection positions remain aligned with the unmodified composition.
    local natural_input = input:gsub("[!@#$]", shared_tones)
    interleave({ env.natural_tone, env.cantonese }, input, seg, nil, true, {natural_input, input},
      function(seen) corrections(input, seg, env, true, seen, 3) end)
  elseif input:find(zhuyin_only) then
    for c in iterator(env.zhuyin, input, seg) do yield(c) end
  elseif input:find(mandarin_tone) then
    interleave({ env.zhuyin, env.natural_tone }, input, seg, nil, true)
  else
    interleave({ env.natural, env.zhuyin, env.cantonese, env.english, env.japanese, env.aux }, input, seg, 5, nil, nil,
      function(seen) corrections(input, seg, env, false, seen, 3) end)
  end
end
return M

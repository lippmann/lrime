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

local function interleave(components, input, seg, japanese, strict, raw_by_stream)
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
    interleave({ env.natural_tone, env.cantonese }, input, seg, nil, true, {natural_input, input})
  elseif input:find(zhuyin_only) then
    for c in iterator(env.zhuyin, input, seg) do yield(c) end
  elseif input:find(mandarin_tone) then
    interleave({ env.zhuyin, env.natural_tone }, input, seg, nil, true)
  else
    interleave({ env.natural, env.zhuyin, env.cantonese, env.english, env.japanese, env.aux }, input, seg, 5)
  end
end
return M

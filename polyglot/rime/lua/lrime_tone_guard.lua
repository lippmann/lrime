-- Reserved skin keys are phonetic controls, never literal punctuation in
-- Chinese mode. A second tone key edits the previous tone.
local tones = { [33]="!", [64]="@", [35]="#", [36]="$", [37]="%", [94]="^" }
local symbols = { ["!"]=true, ["@"]=true, ["#"]=true, ["$"]=true, ["%"]=true, ["^"]=true }
return function(key, env)
  local tone = tones[key.keycode]
  if key:release() or key:ctrl() or key:alt() or key:super() then return 2 end
  -- The dedicated Zhuyin first-tone key sends '='. Leave its normal
  -- phonetic handling intact, but never commit a stray or repeated '='.
  if key.keycode == 61 then
    local c = env.engine.context
    if c:get_option("ascii_mode") then return 2 end
    if not c:is_composing() or c.input:sub(-1) == "=" then return 1 end
    return 2
  end
  if not tone then return 2 end
  local c = env.engine.context
  if c:get_option("ascii_mode") then return 2 end
  local raw = c.input
  if not c:is_composing() or c.caret_pos ~= #raw then return 1 end
  local tail = raw:sub(-1)
  local last_tone = symbols[tail] and tail or nil
  if last_tone then
    if last_tone == tone then return 1 end
    c:pop_input(1)
  elseif not tail:match("[a-z]") then
    return 1
  end
  c:push_input(tone)
  local candidate = c:get_selected_candidate()
  if not candidate or candidate._end < #c.input then
    c:pop_input(1)
    if last_tone then c:push_input(last_tone) end
  end
  return 1
end

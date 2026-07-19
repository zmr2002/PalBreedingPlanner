local BreedingQuery = {}
BreedingQuery.__index = BreedingQuery

local function normalized_text(value)
    return string.lower(tostring(value or ""))
end

local function recipe_key(recipe)
    return table.concat({
        recipe.parent_a_id,
        recipe.parent_a_gender,
        recipe.parent_b_id,
        recipe.parent_b_gender,
        recipe.is_special and "1" or "0",
    }, "\31")
end

local function recipe_less(left, right)
    if left.parent_a_id ~= right.parent_a_id then
        return left.parent_a_id < right.parent_a_id
    end
    if left.parent_a_gender ~= right.parent_a_gender then
        return left.parent_a_gender < right.parent_a_gender
    end
    if left.parent_b_id ~= right.parent_b_id then
        return left.parent_b_id < right.parent_b_id
    end
    if left.parent_b_gender ~= right.parent_b_gender then
        return left.parent_b_gender < right.parent_b_gender
    end
    return left.is_special and not right.is_special
end

function BreedingQuery.new(data)
    assert(type(data) == "table", "breeding data must be a table")
    assert(type(data.pals) == "table", "breeding data is missing pals")
    assert(
        type(data.recipes_by_child) == "table",
        "breeding data is missing recipes_by_child"
    )
    return setmetatable({ data = data }, BreedingQuery)
end

function BreedingQuery:get_pal(pal_id)
    local pal = self.data.pals[pal_id]
    if pal == nil then
        return nil
    end
    return {
        pal_id = pal_id,
        internal_key = pal[1],
        fallback_name = pal[2],
    }
end

function BreedingQuery:get_recipes(child_id)
    local source = self.data.recipes_by_child[child_id]
    if source == nil then
        return {}
    end

    local results = {}
    local seen = {}
    for _, encoded in ipairs(source) do
        local recipe = {
            parent_a_id = encoded[1],
            parent_a_gender = encoded[2],
            parent_b_id = encoded[3],
            parent_b_gender = encoded[4],
            is_special = encoded[5] == true,
        }
        local key = recipe_key(recipe)
        if not seen[key] then
            seen[key] = true
            results[#results + 1] = recipe
        end
    end
    table.sort(results, recipe_less)
    return results
end

function BreedingQuery:search_pals(search_text, display_name_resolver, limit)
    local needle = normalized_text(search_text)
    local maximum = math.max(0, tonumber(limit) or 100)
    local matches = {}

    for pal_id, pal in pairs(self.data.pals) do
        local display_name = pal[2]
        if display_name_resolver ~= nil then
            local resolved = display_name_resolver(pal_id, pal[2])
            if resolved ~= nil and resolved ~= "" then
                display_name = resolved
            end
        end
        local searchable = normalized_text(display_name) .. "\31" .. normalized_text(pal_id)
        if needle == "" or string.find(searchable, needle, 1, true) ~= nil then
            matches[#matches + 1] = {
                pal_id = pal_id,
                display_name = display_name,
            }
        end
    end

    table.sort(matches, function(left, right)
        local left_name = normalized_text(left.display_name)
        local right_name = normalized_text(right.display_name)
        if left_name ~= right_name then
            return left_name < right_name
        end
        return left.pal_id < right.pal_id
    end)

    while #matches > maximum do
        table.remove(matches)
    end
    return matches
end

return BreedingQuery

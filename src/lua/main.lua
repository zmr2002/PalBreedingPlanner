local MOD_NAME = "BreedingPlanner"
local MOD_ACTOR_CLASS =
    "BlueprintGeneratedClass /Game/Mods/BreedingPlanner/ModActor.ModActor_C"
local WIDGET_CLASS =
    "WidgetBlueprintGeneratedClass /Game/Mods/BreedingPlanner/WBP_BreedingPlanner.WBP_BreedingPlanner_C"

local data = require("breeding_data")
local BreedingQuery = require("breeding_query")
local query = BreedingQuery.new(data)

local function log(message)
    print(string.format("[%s] %s\n", MOD_NAME, message))
end

local function valid_object(object)
    return object ~= nil and object:IsValid()
end

local function bound_function(object, function_name)
    if not valid_object(object) then
        return nil
    end
    local candidate = object[function_name]
    if candidate == nil or not candidate:IsValid() then
        return nil
    end
    return candidate
end

local function find_mod_actor()
    local actors = FindAllOf("ModActor_C")
    if actors == nil then
        return nil
    end
    for _, actor in ipairs(actors) do
        if valid_object(actor) and actor:GetClass():GetFullName() == MOD_ACTOR_CLASS then
            return actor
        end
    end
    return nil
end

local function toggle_panel()
    local actor = find_mod_actor()
    if actor == nil then
        log("F8 ignored: BreedingPlanner ModActor is not available in the current map")
        return
    end
    local toggle = bound_function(actor, "ToggleBreedingPlanner")
    if toggle == nil then
        log("F8 ignored: ToggleBreedingPlanner is missing from ModActor")
        return
    end
    toggle()
end

local function parameter_string(parameter)
    if parameter == nil then
        return ""
    end
    local value = parameter:get()
    if value == nil then
        return ""
    end
    if type(value) == "string" then
        return value
    end
    if value.ToString ~= nil then
        return value:ToString()
    end
    return tostring(value)
end

local function send_recipes(widget, child_id)
    local clear_rows = bound_function(widget, "BreedingPlanner_ClearRecipeRows")
    local add_row = bound_function(widget, "BreedingPlanner_AddRecipeRow")
    local finish_rows = bound_function(widget, "BreedingPlanner_FinishRecipeRows")
    if clear_rows == nil or add_row == nil or finish_rows == nil then
        log("Query ignored: one or more Widget bridge functions are missing")
        return
    end

    local recipes = query:get_recipes(child_id)
    clear_rows()
    for _, recipe in ipairs(recipes) do
        add_row(
            recipe.parent_a_id,
            recipe.parent_a_gender,
            recipe.parent_b_id,
            recipe.parent_b_gender,
            recipe.is_special
        )
    end
    finish_rows(child_id, #recipes)
    log(string.format("Query %s returned %d recipes", child_id, #recipes))
end

RegisterCustomEvent("BreedingPlanner_QueryTarget", function(context_parameter, child_parameter)
    local context = context_parameter:get()
    if not valid_object(context) or context:GetClass():GetFullName() ~= WIDGET_CLASS then
        return
    end
    local child_id = parameter_string(child_parameter)
    if child_id == "" then
        log("Query ignored: ChildId is empty")
        return
    end
    send_recipes(context, child_id)
end)

RegisterKeyBind(Key.F8, function()
    ExecuteInGameThread(toggle_panel)
end)

log(string.format(
    "Loaded data for game %s, build %s",
    data.game_version,
    data.steam_build_id
))

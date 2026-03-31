local toggleterm = require("toggleterm")
local Terminal = require("toggleterm.terminal").Terminal
local root = require("core.root")

toggleterm.setup({
    open_mapping = [[<c-\>]],
    direction = "horizontal",
    size = 14,
    shade_terminals = false,
    start_in_insert = true,
    persist_size = true,
    close_on_exit = false,
    float_opts = {
        border = "rounded",
    },
})

local function toggle(term)
    term.dir = root.find()
    term:toggle()
end

local terminals = {
    horizontal = Terminal:new({
        hidden = true,
        direction = "horizontal",
        close_on_exit = false,
    }),
    floating = Terminal:new({
        hidden = true,
        direction = "float",
        close_on_exit = false,
    }),
}

local M = {}

function M.toggle_horizontal()
    toggle(terminals.horizontal)
end

function M.toggle_float()
    toggle(terminals.floating)
end

return M

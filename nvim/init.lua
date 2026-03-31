local init_file = debug.getinfo(1, "S").source:sub(2)
local config_root = vim.fn.fnamemodify(init_file, ":p:h")
vim.opt.rtp:prepend(config_root)

require("core.options")
require("core.keymaps")
require("core.autocmds")
require("core.diagnostics")
require("plugins")

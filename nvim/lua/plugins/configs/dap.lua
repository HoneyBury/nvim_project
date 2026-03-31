local dap = require("dap")
local dapui = require("dapui")
local mason_nvim_dap = require("mason-nvim-dap")
local dap_python = require("dap-python")
local python_env = require("core.python")

dapui.setup()

mason_nvim_dap.setup({
    ensure_installed = { "python", "codelldb" },
    automatic_installation = false,
    handlers = {},
})

local python = python_env.detect_from_buffer(0)
if not python or python == "" then
    python = vim.fn.exepath("python3") ~= "" and vim.fn.exepath("python3") or "python"
end

dap_python.setup(python)

dap.listeners.after.event_initialized["dapui_config"] = function()
    dapui.open()
end

dap.listeners.before.event_terminated["dapui_config"] = function()
    dapui.close()
end

dap.listeners.before.event_exited["dapui_config"] = function()
    dapui.close()
end

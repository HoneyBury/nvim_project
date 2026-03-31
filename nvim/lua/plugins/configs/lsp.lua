local mason_lspconfig = require("mason-lspconfig")
local python_env = require("core.python")

local capabilities = vim.lsp.protocol.make_client_capabilities()
local ok_cmp, cmp_nvim_lsp = pcall(require, "cmp_nvim_lsp")
if ok_cmp then
    capabilities = cmp_nvim_lsp.default_capabilities(capabilities)
end

local servers = {
    pyright = {
        root_markers = {
            "pyproject.toml",
            "setup.py",
            "setup.cfg",
            "requirements.txt",
            ".venv",
            "venv",
            ".git",
        },
        before_init = function(_, config)
            local python = python_env.find_local_python(config.root_dir or vim.fn.getcwd())
            if python then
                config.settings = config.settings or {}
                config.settings.python = config.settings.python or {}
                config.settings.python.pythonPath = python
            end
        end,
        settings = {
            python = {
                analysis = {
                    diagnosticMode = "openFilesOnly",
                    typeCheckingMode = "basic",
                    autoSearchPaths = true,
                    useLibraryCodeForTypes = true,
                },
            },
        },
    },
    clangd = {
        cmd = { "clangd", "--background-index", "--clang-tidy" },
        root_markers = {
            "compile_commands.json",
            "compile_flags.txt",
            "CMakeLists.txt",
            ".git",
        },
    },
}

mason_lspconfig.setup({
    ensure_installed = vim.tbl_keys(servers),
    automatic_enable = false,
})

for server_name, config in pairs(servers) do
    config.capabilities = capabilities
    vim.lsp.config(server_name, config)
    vim.lsp.enable(server_name)
end

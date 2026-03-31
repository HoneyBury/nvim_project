require("mason-tool-installer").setup({
    ensure_installed = {
        "black",
        "clang-format",
        "clangd",
        "codelldb",
        "debugpy",
        "pyright",
        "ruff",
        "stylua",
    },
    auto_update = false,
    run_on_start = false,
})

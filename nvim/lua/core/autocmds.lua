local group = vim.api.nvim_create_augroup("nvim_project_core", { clear = true })

vim.api.nvim_create_autocmd("TextYankPost", {
    group = group,
    callback = function()
        vim.highlight.on_yank({ timeout = 180 })
    end,
})

vim.api.nvim_create_autocmd("LspAttach", {
    group = group,
    callback = function(event)
        local opts = { buffer = event.buf, silent = true }
        local map = vim.keymap.set
        map("n", "gd", vim.lsp.buf.definition, opts)
        map("n", "gD", vim.lsp.buf.declaration, opts)
        map("n", "gr", vim.lsp.buf.references, opts)
        map("n", "gi", vim.lsp.buf.implementation, opts)
        map("n", "K", vim.lsp.buf.hover, opts)
        map("n", "<leader>rn", vim.lsp.buf.rename, opts)
        map("n", "<leader>ca", vim.lsp.buf.code_action, opts)
        map("n", "<leader>f", function()
            require("conform").format({
                async = true,
                lsp_format = "fallback",
            })
        end, opts)
    end,
})

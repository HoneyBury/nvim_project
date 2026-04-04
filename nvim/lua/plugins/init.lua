local sources = require("core.sources")
local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
if vim.env.NVIM_PROJECT_NO_BOOTSTRAP == "1" then
    return
end

if not vim.loop.fs_stat(lazypath) then
    vim.fn.system({
        "git",
        "clone",
        "--filter=blob:none",
        sources.lazy_bootstrap_url(),
        "--branch=stable",
        lazypath,
    })
end
vim.opt.rtp:prepend(lazypath)

require("lazy").setup(require("plugins.specs"), {
    git = {
        url_format = sources.github_url_format(),
    },
    lockfile = vim.fn.stdpath("config") .. "/lazy-lock.json",
})

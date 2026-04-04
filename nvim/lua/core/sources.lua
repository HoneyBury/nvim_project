local M = {}

local function resolve_path(value)
    if not value or value == "" then
        return nil
    end
    if value:match("^%a:[/\\]") or value:match("^/") then
        return vim.fs.normalize(value)
    end
    return vim.fs.normalize(vim.fn.stdpath("config") .. "/" .. value)
end

local function split_registries(value)
    if not value or value == "" then
        return {}
    end
    local sep = package.config:sub(3, 3)
    local items
    if sep == ";" then
        items = vim.split(value, sep, { trimempty = true })
    else
        items = vim.split(value, ",", { trimempty = true })
    end
    if #items > 0 then
        return items
    end
    return vim.split(value, sep, { trimempty = true })
end

function M.prefer_offline()
    return vim.env.NVIM_PROJECT_PREFER_OFFLINE ~= "0"
end

function M.github_repo_root()
    return resolve_path(vim.env.NVIM_PROJECT_GITHUB_REPO_ROOT or "vendor/offline/github/repos")
end

function M.github_url_format()
    local repo_root_value = vim.env.NVIM_PROJECT_GITHUB_REPO_ROOT
    if M.prefer_offline() and repo_root_value and repo_root_value ~= "" then
        local repo_root = resolve_path(repo_root_value)
        if repo_root and vim.loop.fs_stat(repo_root) then
            return vim.uri_from_fname(repo_root) .. "/%s.git"
        end
    end
    local value = vim.env.NVIM_PROJECT_GITHUB_URL_FORMAT
    if value and value ~= "" then
        return value
    end
    return "https://github.com/%s.git"
end

function M.plugin_clone_url(repo)
    local repo_root = M.github_repo_root()
    if M.prefer_offline() and repo_root then
        local candidate = vim.fs.joinpath(repo_root, repo .. ".git")
        if vim.loop.fs_stat(candidate) then
            return vim.uri_from_fname(candidate)
        end
    end
    return string.format(M.github_url_format(), repo)
end

function M.lazy_bootstrap_url()
    return M.plugin_clone_url("folke/lazy.nvim")
end

function M.mason_registries()
    local registries = split_registries(vim.env.NVIM_PROJECT_MASON_REGISTRIES)
    if #registries > 0 then
        return registries
    end
    return nil
end

return M

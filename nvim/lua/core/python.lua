local M = {}

local function python_candidates(root)
    if vim.fn.has("win32") == 1 then
        return {
            root .. "\\.venv\\Scripts\\python.exe",
            root .. "\\venv\\Scripts\\python.exe",
        }
    end
    return {
        root .. "/.venv/bin/python",
        root .. "/venv/bin/python",
    }
end

function M.find_local_python(root)
    if not root or root == "" then
        return nil
    end
    for _, candidate in ipairs(python_candidates(root)) do
        if vim.fn.executable(candidate) == 1 then
            return candidate
        end
    end
    return nil
end

function M.detect_from_buffer(bufnr)
    bufnr = bufnr or 0
    local path = vim.api.nvim_buf_get_name(bufnr)
    if path == "" then
        path = vim.fn.getcwd()
    end
    local root = vim.fs.root(path, { ".venv", "venv", "pyproject.toml", "setup.py", ".git" })
    if not root then
        return nil
    end
    return M.find_local_python(root)
end

return M

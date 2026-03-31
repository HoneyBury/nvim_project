local M = {}

local markers = {
    ".git",
    "compile_commands.json",
    "compile_flags.txt",
    "CMakeLists.txt",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "requirements.txt",
    "conanfile.py",
    "conanfile.txt",
}

function M.find(bufnr)
    local buffer = bufnr or 0
    local name = vim.api.nvim_buf_get_name(buffer)
    local start = name ~= "" and vim.fn.fnamemodify(name, ":p:h") or vim.fn.getcwd()
    local root = vim.fs.root(start, markers)
    return root or vim.fn.getcwd()
end

return M

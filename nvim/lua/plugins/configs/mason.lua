local sources = require("core.sources")

local opts = {}
local registries = sources.mason_registries()
if registries then
    opts.registries = registries
end

require("mason").setup(opts)

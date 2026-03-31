local telescope = require("telescope")

telescope.setup({
    defaults = {
        layout_strategy = "horizontal",
        sorting_strategy = "ascending",
        prompt_prefix = " > ",
        selection_caret = "  ",
        file_ignore_patterns = {
            "^%.git/",
            "^cache/bootstrap/",
        },
        layout_config = {
            prompt_position = "top",
        },
    },
    pickers = {
        find_files = {
            hidden = true,
        },
    },
})

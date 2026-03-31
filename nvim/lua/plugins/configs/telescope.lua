local telescope = require("telescope")

telescope.setup({
    defaults = {
        layout_strategy = "horizontal",
        sorting_strategy = "ascending",
        prompt_prefix = " > ",
        selection_caret = "  ",
        layout_config = {
            prompt_position = "top",
        },
    },
})

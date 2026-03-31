require("nvim-tree").setup({
    hijack_cursor = true,
    sync_root_with_cwd = true,
    respect_buf_cwd = true,
    update_focused_file = {
        enable = true,
        update_root = true,
    },
    filters = {
        dotfiles = false,
        git_ignored = false,
    },
    view = {
        width = 32,
        preserve_window_proportions = true,
    },
    renderer = {
        group_empty = true,
        highlight_git = true,
        icons = {
            show = {
                git = true,
                folder = true,
                file = true,
                folder_arrow = false,
            },
        },
    },
    actions = {
        open_file = {
            quit_on_open = false,
        },
    },
    git = {
        enable = true,
        ignore = false,
    },
})

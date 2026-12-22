return {
    {
        "neovim/nvim-lspconfig",
        opts = {
            -- Minimal diagnostics
            diagnostics = {
                virtual_text = false,
                virtual_lines = false,
                underline = false,
                update_in_insert = false,
                signs = true,
            },

            -- Use Pacman-installed tools
            servers = {
                ty = {
                    mason = false,
                    cmd = { "/usr/bin/ty", "server" },
                },
                ruff = {
                    mason = false,
                    cmd = { "/usr/bin/ruff", "server" },
                },
            },
        },
    },
}

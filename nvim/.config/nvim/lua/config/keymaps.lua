-- Keymaps are automatically loaded on the VeryLazy event
-- Default keymaps that are always set: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/keymaps.lua
-- Add any additional keymaps here

-- Run Python using uv
vim.keymap.set("n", "<leader>rp", function()
    if vim.bo.filetype ~= "python" then
        vim.notify("Not a Python file", vim.log.levels.WARN)
        return
    end

    vim.cmd("write")

    local file = vim.fn.expand("%:p")
    local root = vim.fs.root(0, "pyproject.toml") or vim.fn.expand("%:p:h")

    Snacks.terminal.open({ "uv", "run", file }, {
        cwd = root,
        auto_close = false,
        win = {
            position = "float",
            border = "rounded",
            width = 0.8,
            height = 0.6,
        },
    })
end, { desc = "Run Python" })

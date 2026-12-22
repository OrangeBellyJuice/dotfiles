# Disable welcome message
set -g fish_greeting

if status is-interactive
    # Directory listings
    alias ls 'eza --icons=auto --group-directories-first'
    alias ll 'eza -lh --icons=auto --group-directories-first --git --no-user'
    alias la 'eza -lah --icons=auto --group-directories-first --git --no-user'
    alias lt 'eza --tree --level=2 --icons=auto --group-directories-first'

    # Bat - inherit terminal colours
    set -gx BAT_THEME ansi

    # Fuzzy finder
    set -gx FZF_DEFAULT_OPTS "--height=60% --layout=reverse --border=rounded"
    set -gx FZF_CTRL_T_OPTS "--preview 'bat --color=always --style=numbers --line-range=:300 -- {}'"
    set -gx FZF_ALT_C_OPTS "--preview 'eza --tree --level=2 --color=always --icons=always {}'"

    fzf --fish | source

    # Smarter directory navigation
    zoxide init fish | source
end

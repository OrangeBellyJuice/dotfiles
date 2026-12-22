# Disable welcome message
set -g fish_greeting

if status is-interactive
    # Commands to run in interactive sessions can go here
end

# Better directory listings
if status is-interactive; and type -q eza
    alias ls 'eza --icons=auto --group-directories-first'
    alias ll 'eza -lh --icons=auto --group-directories-first --git --no-user'
    alias la 'eza -lah --icons=auto --group-directories-first --git --no-user'
    alias lt 'eza --tree --level=2 --icons=auto --group-directories-first'
end

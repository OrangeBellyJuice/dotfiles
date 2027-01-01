function dots-refresh --description 'Refresh dotfile snapshots without staging or committing'
    command /usr/bin/python3 -I "$HOME/dotfiles/scripts/dots_refresh.py" $argv
end

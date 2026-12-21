function dots-refresh
    set -l repo ~/dotfiles
    set -l tmp (mktemp -d)
    
    pacman -Qqen > $tmp/pacman.txt; or return
    pacman -Qqem > $tmp/foreign.txt
    noctalia config export merged --credentials omit > $tmp/config.toml; or return
    
    sed -i '/^\[location\]$/,/^\[/{ /^address = /d; }' $tmp/config.toml
    noctalia config validate $tmp/config.toml; or return
    
    mv $tmp/pacman.txt $repo/packages/
    mv $tmp/foreign.txt $repo/packages/
    mv $tmp/config.toml $repo/noctalia/.config/noctalia/
    
    cp /etc/systemd/zram-generator.conf $repo/system/etc/systemd/
    cp /etc/greetd/config.toml $repo/system/etc/greetd/
    
    rmdir $tmp
    git -C $repo status --short
end

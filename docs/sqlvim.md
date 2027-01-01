# Local SQL in Neovim on Fedora

I use `sqlvim` for database work and plain `nvim` for everything else.
The launcher uses the existing PostgreSQL 18 container and DuckDB CLI.
It requires Python 3.11 or later and the LazyVim SQL extra.

## Install and check

After setting up the Fedora databases, run these commands from Fish.

```fish
cd ~/dotfiles
stow -nv --no-folding -d machines/desktop -t "$HOME" local-sql
and stow -v --no-folding -d machines/desktop -t "$HOME" local-sql
and pgstart
and ~/.local/bin/sqlvim --check
```

The check launches headless Neovim with the Dadbod adapters under
`stdpath('data')/lazy/vim-dadbod`. It checks SQL file input, a PostgreSQL
metadata query and a DuckDB query. The first use creates the local DuckDB
file if needed. It does not create any tables or run migrations.

## Query

Run `sqlvim +DBUI` from a terminal as your usual user. Inside the editor
use `:DBUIToggle` or Space followed by uppercase D. Expand a connection
and open a new query buffer under it. Use `:DB` with the selected text
or the query mapping shown in the buffer. Check the connected database
with `SELECT current_database(), version();`.

| Connection | Target |
| --- | --- |
| Postgres analytics | Database `analytics` inside `local-postgres-postgres-1` |
| DuckDB local | `~/Projects/local-duckdb/analytics.duckdb` |

These are separate databases. An empty schema is normal on a new database.
To run a quick query without selecting a connection in the drawer:

```vim
:DB postgresql:///analytics SELECT current_database(), current_user;
:execute "DB duckdb:" . $SQLVIM_DUCK . " SELECT 42;"
```

## Session boundaries

The launcher validates sudo in the original terminal. Neovim runs as the
desktop user. A temporary directory with mode 0700 contains a Unix socket
and a session-only psql command. The launcher forwards Dadbod requests
to the fixed container with Docker exec as the container's postgres user.
The client opens SQL files as the desktop user and streams them over stdin.
Paths mentioned inside SQL or psql commands still refer to the container.

This grants access to a database superuser for the session. Use trusted
projects and SQL. Other processes running as the same desktop user can
also use the session socket. No Docker group change, password file in Git,
sudoers rule, host psql package or published port is required. The launcher
does not read the project .env or keep sudo alive. If authorization expires,
save your work and restart sqlvim from Fish. For a full interactive psql
session use `pgshell`. The adapter command supports local Dadbod calls only.

Closing the editor cleans up its session directory on normal exit.
PostgreSQL continues running until `pgstop`. Use `dockerstop` when no
containers are running. To uninstall the launcher, remove the Stow link
for `~/.local/bin/sqlvim` and its source from the desktop package. Leave
the database directory and Docker volume in place to preserve your data.

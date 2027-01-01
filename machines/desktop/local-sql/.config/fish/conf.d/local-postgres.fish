# Desktop only. Keep the password and live Compose project outside dotfiles.
# Loading this file does not start Docker or run any commands.
function __desktop_pg_compose
    set -l project "$HOME/Projects/local-postgres"
    if not test -f "$project/compose.yaml"; or not test -f "$project/.env"
        echo "Expected compose.yaml and .env in $project" >&2
        return 1
    end
    command sudo docker compose --project-directory "$project" \
        --env-file "$project/.env" -f "$project/compose.yaml" $argv
end

function pgstart --description 'Start Docker and wait for the local PostgreSQL health check'
    command sudo systemctl start docker.socket docker.service
    and __desktop_pg_compose up -d --wait postgres
end

function pgstatus --description 'Show local PostgreSQL status without starting Docker'
    if not command systemctl is-active --quiet docker.service
        echo 'Docker is stopped. Run pgstart to start PostgreSQL.'
        return 0
    end
    __desktop_pg_compose ps --all postgres
end

function pgshell --description 'Open psql on analytics or pass arguments to psql'
    if not command systemctl is-active --quiet docker.service
        echo 'Docker is stopped. Run pgstart first.' >&2
        return 1
    end
    set -l tty_opts
    if not isatty stdin; or not isatty stdout
        set tty_opts -T
    end
    __desktop_pg_compose exec $tty_opts postgres psql -X -U postgres -d analytics $argv
end

function pgstop --description 'Stop PostgreSQL and retain its data'
    if command systemctl is-active --quiet docker.service
        __desktop_pg_compose stop postgres
    else
        echo 'Docker is already stopped.'
    end
end

function dockerstop --description 'Stop Docker and its socket only when no containers are running'
    if command systemctl is-active --quiet docker.service
        set -l running (command sudo docker ps --format '{{.Names}}')
        or return 1
        if test (count $running) -gt 0
            echo "Docker is still in use by: $running" >&2
            echo 'Stop those containers first. Use pgstop for the local PostgreSQL service.' >&2
            return 1
        end
    end
    command sudo systemctl stop docker.socket docker.service
end

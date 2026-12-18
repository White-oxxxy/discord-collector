contracts := env("DISCORD_CONTRACTS", "../discord-contracts")
protobuf := "src/infra/adapters/message_broker/protobuf"

default:
    @just --list

test:
    uv run --locked pytest --cov=src

unit:
    uv run --locked pytest tests/unit

contract:
    uv run --locked pytest tests/contract

check-contracts:
    just --justfile "{{ contracts }}/.justfile" build
    diff -u "{{ protobuf }}/events.lock" "{{ contracts }}/dist/events.lock"
    cmp "{{ protobuf }}/events.pb" "{{ contracts }}/dist/events.pb"
    just contract

[script('bash', '-eu')]
update-contracts:
    just --justfile "{{ contracts }}/.justfile" check "{{ justfile_directory() }}/{{ protobuf }}"
    target="{{ protobuf }}"
    backup=$(mktemp -d)
    cp "$target/events.pb" "$target/events.lock" "$backup/"
    trap 'mv "$backup/events.pb" "$backup/events.lock" "$target/"; rmdir "$backup"' EXIT
    cp "{{ contracts }}/dist/events.pb" "{{ contracts }}/dist/events.lock" "$target/"
    just contract
    trap - EXIT
    rm "$backup/events.pb" "$backup/events.lock"
    rmdir "$backup"

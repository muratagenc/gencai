# Copyright 2026 Murat A. Genc. Apache-2.0.
complete -c gencai -n '__fish_use_subcommand' -a 'run check explain hw'
complete -c gencai -n '__fish_seen_subcommand_from run check' -a '(__fish_complete_path)'
complete -c gencai -n '__fish_seen_subcommand_from check' -l format -a 'text json'
complete -c gencai -n '__fish_seen_subcommand_from hw' -l json -l explain -l no-save
complete -c gencai -l version

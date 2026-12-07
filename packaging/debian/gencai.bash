# Copyright 2026 Murat A. Genc. Apache-2.0.
# bash completion for gencai
_exc_complete() {
    local cur prev
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    if [ "$COMP_CWORD" -eq 1 ]; then
        COMPREPLY=( $(compgen -W "run check explain hw --version --help" -- "$cur") )
    elif [ "$prev" = "explain" ]; then
        COMPREPLY=( $(compgen -W "E001 E002 E003 E004 E005 E010 E011 E012 E013 E014 E015 E016 E020 E021 E022 E023 E030 E031 E040 E044 E050 E052" -- "$cur") )
    elif [ "$prev" = "hw" ]; then
        COMPREPLY=( $(compgen -W "--json --explain --no-save" -- "$cur") )
    elif [ "$prev" = "check" ]; then
        COMPREPLY=( $(compgen -W "--format=text --format=json" -- "$cur") )
    else
        COMPREPLY=( $(compgen -f -X '!*.gai' -- "$cur") )
    fi
}
complete -F _exc_complete gencai

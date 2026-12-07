#compdef gencai
# Copyright 2026 Murat A. Genc. Apache-2.0.
_arguments '1:command:(run check explain hw)' '*:file:_files -g "*.gai"' '--version[show version]' '--format=[diagnostic format]:format:(text json)' '--json[JSON hardware profile]' '--explain[explain error or hardware]' '--no-save[do not save hardware profile]'

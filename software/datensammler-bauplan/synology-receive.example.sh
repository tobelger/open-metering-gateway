#!/bin/bash
# Eine eigene Kopie pro Haus. Festen Verzeichnispfad vor Einrichtung ändern.
set -euo pipefail
umask 077
repository=/volume1/MessdatenBackup/haus-a
request=${SSH_ORIGINAL_COMMAND:-}
if [[ "$request" =~ ^delta[[:space:]]([0-9]{4}-[0-9]{2}-[0-9]{2})$ ]]; then
    exec /bin/python3 -B "$repository/chunk_repository.py" "$repository" receive "${BASH_REMATCH[1]}"
fi
exit 64

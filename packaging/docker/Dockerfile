# Copyright 2026 Murat A. Genc. Apache-2.0.
FROM python:3.12-slim
LABEL org.opencontainers.image.title="gencai" \
      org.opencontainers.image.authors="Murat A. Genc" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.source="https://github.com/muratagenc/gencai"
WORKDIR /opt/gencai
COPY gencai ./gencai
COPY examples ./examples
COPY LICENSE NOTICE AUTHORS.md ./
ENV PYTHONPATH=/opt/gencai
RUN printf '%s\n' '#!/bin/sh' 'exec /usr/local/bin/python -m gencai "$@"' > /usr/local/bin/gencai \
    && chmod 755 /usr/local/bin/gencai \
    && gencai --version \
    && gencai hw --no-save >/dev/null
WORKDIR /work
ENTRYPOINT ["gencai"]
CMD ["--help"]

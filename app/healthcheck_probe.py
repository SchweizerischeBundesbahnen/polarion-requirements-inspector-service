"""Probe of the container healthcheck: exits with 0 if the service answers on /version.

http.client uses no proxy, so a proxy configured for the container does not get the probe.
"""

import http.client
import os
import sys

# The healthcheck of the image gives the probe 3 seconds
TIMEOUT_SECONDS = 2.5


def main() -> int:
    try:
        connection = http.client.HTTPConnection("localhost", int(os.environ.get("PORT", "9081")), timeout=TIMEOUT_SECONDS)
        connection.request("GET", "/version")
        status = connection.getresponse().status
    except (OSError, ValueError, http.client.HTTPException) as error:
        sys.stderr.write(f"{error}\n")
        return 1
    if status != http.HTTPStatus.OK:
        sys.stderr.write(f"The service answered {status}\n")
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

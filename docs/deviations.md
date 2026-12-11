# Logged deviations

- aiohttp `shutdown_timeout` defaults to 60 s, equal to the deployment `terminationGracePeriodSeconds` (60 s): a handler stuck until the timeout leaves no time to close the DB pool before SIGKILL. Set `shutdown_timeout` below the grace period if it shows up.

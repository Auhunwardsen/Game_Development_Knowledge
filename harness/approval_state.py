"""A negative status in any supported field takes precedence over approval."""


def inactive(row):
    return bool(row.get('stale') or row.get('rejected') or any(
        str(row.get(key, '')).strip().casefold() in ('stale', 'rejected')
        for key in ('state', 'stage', 'status', 'approval')))

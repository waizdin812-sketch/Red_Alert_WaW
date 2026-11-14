"""Shared read-only observation of the verified native SYNC selector."""


def read_sync_diagnostic_state(read):
    """Observe selector state, never infer that its branch actually executed."""
    try:
        signature = bytes(read(0x64CC61, 9))
        if signature != bytes.fromhex('a08048b00084c07439'):
            return dict(available=False, reason='selector-bytes-mismatch',
                        actual_bytes=signature.hex())
        def exact(address, size):
            raw = bytes(read(address, size))
            if len(raw) != size:
                raise ValueError('Incomplete diagnostic-state read')
            return int.from_bytes(raw, 'little')
        before = exact(0xA8ED84, 4)
        flag = exact(0xB04880, 1)
        after = exact(0xA8ED84, 4)
        return dict(available=True, selector_verified=True, raw_enable_mp_sync_debug=flag,
                    selected_report_if_mismatch=('history-slots' if flag else 'current-player'),
                    frame_before=before, frame_after=after, same_frame=before == after,
                    scope='Sequential reads; does not prove a mismatch or branch execution')
    except Exception as exc:
        return dict(available=False, reason='read-failed', error=str(exc))
